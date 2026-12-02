"""Drive the historical 0.5.0 PBW through native buttons and QMP touch.

Run with pebble-tool's Python and --pbw pointing to the archived 0.5.0 PBW.
Each run owns a fresh profile.
No AppMessage test backdoor is compiled into the game.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time
from types import SimpleNamespace
from uuid import UUID

SDK_VERSION = '4.33.1'
SDK = Path.home() / 'Library/Application Support/Pebble SDK/SDKs' / SDK_VERSION

ROOT = Path(__file__).resolve().parent.parent
APP = UUID(json.loads((ROOT / 'package.json').read_text())['pebble']['uuid'])


def run(platform, pbw):
    installed_sha = hashlib.sha256(pbw.read_bytes()).hexdigest()
    os.environ['PEBBLE_QEMU_PATH'] = str(SDK / 'toolchain/bin/qemu-pebble')
    os.environ['PATH'] = str(SDK / 'toolchain/bin') + os.pathsep + os.environ['PATH']
    import png
    from pebble_tool.commands.screenshot import ScreenshotCommand
    from pebble_tool.commands.emucontrol import send_data_to_qemu
    import pebble_tool.sdk.emulator as emulator
    from libpebble2.services.install import AppInstaller
    from libpebble2.protocol.apps import AppRunState, AppRunStateStart, AppRunStateStop
    from libpebble2.protocol.logs import AppLogMessage, AppLogShippingControl
    from libpebble2.communication.transports.qemu.protocol import QemuButton

    (ROOT/'build/test').mkdir(parents=True,exist_ok=True)
    helper=ROOT/f'build/test/native-rules-{platform}'
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-Isrc/c','test/native_rules.c',
                    'src/c/game.c','src/c/classic.c','src/c/infinite.c','-o',str(helper)],cwd=ROOT,check=True)
    out = ROOT / 'build/chord-evidence'
    out.mkdir(exist_ok=True)
    state = Path(tempfile.mkdtemp(prefix='emu-', dir=ROOT / 'build'))
    # macOS Unix sockets have short paths; a loopback QMP port avoids that limit.
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0))
        qmp_port = reservation.getsockname()[1]
    def persist(target, version=None):
        p = state / target
        p.mkdir(exist_ok=True)
        return str(p)
    emulator.get_sdk_persist_dir = persist
    emulator.get_emulator_info_path = lambda: str(state / 'emulators.json')
    emulator.get_default_account = lambda: SimpleNamespace(is_logged_in=False)
    bridge = (out / f'{platform}-bridge.log').open('w')
    emulator.ManagedEmulatorTransport._get_output = lambda self: bridge
    cmd = ScreenshotCommand()
    cmd._set_debugging(0)
    def shutdown():
        info = emulator.get_emulator_info(platform, SDK_VERSION)
        if info:
            for key in ('qemu', 'pypkjs', 'websockify'):
                pid = info.get(key, {}).get('pid')
                if pid:
                    ps = subprocess.run(['ps', '-p', str(pid), '-o', 'command='], capture_output=True, text=True)
                    if ps.returncode == 0 and str(state / platform) not in ps.stdout:
                        raise RuntimeError(f'PID {pid} belongs to a different profile')
        cmd._shutdown_platform_emulator(platform, SDK_VERSION)
    original_popen = subprocess.Popen
    def popen(argv, *args, **kwargs):
        if isinstance(argv, list) and Path(argv[0]).name == 'qemu-pebble':
            argv = argv + ['-qmp', f'tcp:127.0.0.1:{qmp_port},server=on,wait=off']
        return original_popen(argv, *args, **kwargs)
    try:
        subprocess.Popen = popen
        watch = cmd._connect_emulator(platform, SDK_VERSION)
        cmd.pebble = watch
    except BaseException:
        shutdown()
        bridge.close()
        raise
    finally:
        subprocess.Popen = original_popen
    qmp_socket = socket.create_connection(('127.0.0.1', qmp_port), timeout=5)
    qmp = qmp_socket.makefile('rwb')
    assert 'QMP' in json.loads(qmp.readline())
    def execute(command, arguments=None):
        qmp.write((json.dumps({'execute': command, 'arguments': arguments or {}}) + '\n').encode())
        qmp.flush()
        while True:
            response = json.loads(qmp.readline())
            if 'error' in response:
                raise RuntimeError(response)
            if 'return' in response:
                return response['return']
    execute('qmp_capabilities')
    logs, frames = [], []
    def log(packet):
        line = str(packet.message)
        logs.append(line)
        if any(prefix in line for prefix in ['HS ', 'HF ', 'HX ']):
            print(line, flush=True)
    handle = watch.register_endpoint(AppLogMessage, log)
    watch.send_packet(AppLogShippingControl(enable=True))
    def fields(line):
        return {k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)}
    def current():
        latest=next(line for line in reversed(logs) if 'HX app=' in line)
        result=fields(latest)
        prefix='HS mode=' if result['app']==2 else 'HF kind='
        line=next((line for line in reversed(logs) if prefix in line), '')
        result.update(fields(line))
        extra='HS seed=' if result['app']==2 else 'HF storage '
        line=next((line for line in reversed(logs) if extra in line), '')
        result.update(fields(line))
        return result
    def count():
        return sum('HX app=' in line for line in logs)
    def response(previous):
        deadline = time.monotonic() + 4
        while count() == previous and time.monotonic() < deadline:
            time.sleep(.02)
        assert count() > previous, 'Native input did not respond'
        time.sleep(.1)
    def button(name, hold=.07):
        previous = count()
        send_data_to_qemu(watch.transport, QemuButton(state=getattr(QemuButton.Button, name)))
        time.sleep(hold)
        send_data_to_qemu(watch.transport, QemuButton(state=0))
        if previous:
            response(previous)
        else:
            time.sleep(.2)
    def expect(**values):
        actual = current()
        assert all(actual[k] == v for k, v in values.items()), (values, actual)
    def grab(name):
        time.sleep(.15)
        pixels = cmd._grab_processed_image(argparse.Namespace(no_correction=True, scale=1, no_open=True, v=0), show_progress=False)
        file = out / f'{platform}-{name}.png'
        png.from_array(pixels, mode='RGBA;8').save(str(file))
        frames.append(str(file.relative_to(ROOT)))
        return pixels
    width, height = (200, 228) if platform == 'emery' else (260, 260)
    x, y = width // 2, 105 if platform == 'emery' else 126
    def pointer(px, py, down):
        events = [{'type': 'abs', 'data': {'axis': axis, 'value': round(value * 32767 / (size - 1))}}
                  for axis, value, size in [('x', px, width), ('y', py, height)]]
        events.append({'type': 'btn', 'data': {'button': 'left', 'down': down}})
        execute('input-send-event', {'events': events})
    def touch(points, interval=.05):
        previous = count()
        for px, py in points:
            pointer(px, py, True)
            time.sleep(interval)
        pointer(*points[-1], False)
        response(previous)
    def modes():
        button('Back')
        for _ in range(4 if current()['app']==2 else 3): button('Down')
        button('Select');expect(picker=1)
    def choose(mode):
        while current()['choice']!=mode:button('Down')
        button('Select');expect(app=mode,picker=0)
    mesh = json.loads(subprocess.check_output(
        ['node', 'tools/geometry.cjs', '--neighbors'], cwd=ROOT))
    def rules(mode,seed):return json.loads(subprocess.check_output([str(helper),str(mode),str(seed)]))
    def go(mode,p):
        if mode==0:
            while current()['selected']!=p[0]:button('Down')
        elif mode==1:
            while (current()['q'],current()['r'])!=tuple(p):
                dq=max(-3,min(3,p[0]-current()['q']));dr=max(-3,min(3,p[1]-current()['r']))
                dx=-22*dq-11*dr;dy=-19*dr;cx=width//2;cy=height//2-10
                touch([(cx-dx/2,cy-dy/2),(cx+dx/2,cy+dy/2)])
        else:
            origin=current()['selected'];queue=[[origin]];seen={origin}
            while queue:
                path=queue.pop(0)
                if path[-1]==p[0]:break
                for n in mesh[path[-1]]:
                    if n not in seen:seen.add(n);queue.append(path+[n])
            button('Up')
            for n in path[1:]:
                for _ in range(6):
                    if current()['neighbor']==n:break
                    button('Down')
                expect(neighbor=n);button('Select')
            button('Back');expect(selected=p[0],mode=0)
    def reset(mode):
        button('Back')
        for _ in range(3 if mode==2 else 2):button('Down')
        button('Select');button('Down');button('Select')
    def settle(mode):
        if mode!=1:return
        deadline=time.monotonic()+30
        while current()['busy'] and time.monotonic()<deadline:time.sleep(.05)
        assert not current()['busy'],'Infinite flood did not finish within budget'
    def identify(mode,seeds):
        settle(mode)
        snap=grab(f'mode-{mode}-opening')
        candidates=[]
        for seed in seeds:
            model=rules(mode,seed)
            if model['open']!=current()['open']:continue
            valid=True
            for _,_,q,r,opened,clue in model['cells']:
                cx=width//2+22*q+11*r;cy=height//2-10+19*r
                if not (16<=cx<width-16 and 57<=cy<height-59):continue
                if platform=='gabbro' and (cx-width/2)**2+(cy-height/2)**2>(width/2-17)**2:continue
                pixel=snap[cy+7][4*(cx+5):4*(cx+5)+3]
                if (max(pixel)==0)!=bool(opened):valid=False;break
            if valid:candidates.append(model)
        print('SEED CANDIDATES',mode,[m['seed'] for m in candidates],flush=True)
        assert len(candidates)==1, 'Opening must identify one actual native board'
        return candidates[0]
    try:
        time.sleep(4);button('Back');AppInstaller(watch,str(pbw)).install()
        watch.send_packet(AppRunState(data=AppRunStateStart(uuid=APP)))
        time.sleep(1);expect(picker=1)
        clock_seed=current()['seed'];clock_start=time.monotonic()
        def times():
            now=clock_seed+int(time.monotonic()-clock_start)
            return range(now-5,now+6)
        for mode in (0,1,2):
            choose(mode);button('Select')
            seed_options=list(times())
            for wrong in (True,False):
                if mode==2:seed_options=[current()['seed']]
                button('Select');time.sleep(.5 if mode!=1 else 1.5)
                model=rules(2,seed_options[0]) if mode==2 else identify(mode,seed_options)
                for retry in range(8):
                    if model['plans']:break
                    reset(mode)
                    seed_options=[model['rng']^t^0xa561 for t in times()] if mode!=2 else [current()['seed']]
                    button('Select');time.sleep(1.5 if mode==1 else .5)
                    model=rules(2,seed_options[0]) if mode==2 else identify(mode,seed_options)
                assert model['plans'];plan=model['plans'][0]
                before=current()['opened' if mode==2 else 'open']
                go(mode,plan['target']);button('Select')
                expect(**{'opened' if mode==2 else 'open':before}) # Too few flags: no chord.
                for mine in plan['mines']:
                    go(mode,mine);button('Select',hold=.65)
                if wrong:
                    go(mode,plan['mines'][0]);button('Select',hold=.65)
                    go(mode,plan['safe']);button('Select',hold=.65)
                go(mode,plan['target']);grab(f'mode-{mode}-before-'+('wrong' if wrong else 'correct'))
                button('Select');time.sleep(1.5 if mode==1 else .2);settle(mode)
                expect(status=(2 if mode==1 else 3) if wrong else current()['status'])
                if not wrong:
                    assert current()['status']!=(2 if mode==1 else 3)
                    assert current()['opened' if mode==2 else 'open']>before
                grab(f'mode-{mode}-'+('wrong-loss' if wrong else 'correct-chord'))
                if wrong:
                    reset(mode)
                    seed_options=[model['rng']^t^0xa561 for t in times()] if mode!=2 else [current()['seed']]
            modes()
        choose(1);reset(1)
        expect(open=0,flags=0)
        for p in [(40,0),(40,-40),(-40,-40),(-40,40),(0,0)]:
            go(1,p);expect(q=p[0],r=p[1])
        # Store one flag in each distinct 8x8 chunk, without opening any cells.
        for i in range(64):
            go(1,(i*8,0));button('Select',hold=.65);expect(flags=i+1,chunks=i+1)
        go(1,(512,0));button('Select',hold=.65);expect(flags=64,chunks=64,full=1)
        grab('infinite-history-full')
        watch.send_packet(AppRunState(data=AppRunStateStop(uuid=APP)));time.sleep(.5)
        watch.send_packet(AppRunState(data=AppRunStateStart(uuid=APP)));time.sleep(.8)
        expect(app=1,q=512,r=0,flags=64,chunks=64,full=1)
        go(1,(0,0));expect(cell=2);button('Select',hold=.65);expect(flags=63,chunks=63)
        go(1,(512,0));button('Select',hold=.65);expect(flags=64,chunks=64,full=0,cell=2)
        grab('infinite-history-reused')
        report={'platform':platform,'pbwSHA256':installed_sha,'passed':True,
          'checks':['native underflag no-op in all modes','native wrong chords lose in all modes',
                    'native correct chords open neighbors in all modes','sphere navigation rotates before chording',
                    'Infinite pan in all directions and return','64-chunk history full refusal','full history exact resume',
                    'old flag retained','empty flag chunk reclaimed'], 'frames':frames,'logs':logs}
        (out/f'{platform}-report.json').write_text(json.dumps(report,indent=2))
        print('PASS native chords/history',platform,flush=True)
    finally:
        (out/f'{platform}-app.log').write_text('\n'.join(logs))
        watch.unregister_endpoint(handle)
        cmd._close_pebble_connection(watch);cmd.pebble=None
        qmp.close();qmp_socket.close();shutdown();bridge.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('platform',choices=['emery','gabbro'])
    parser.add_argument('--pbw', type=Path, required=True,
                        help='path to the historical hexsweeper-0.5.0.pbw (see README.md)')
    args = parser.parse_args()
    if not args.pbw.is_file():
        parser.error(f'Historical 0.5.0 PBW not found: {args.pbw}. Supply its path with --pbw.')
    run(args.platform, args.pbw.resolve())
