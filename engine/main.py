# Save Garage - Copyright (C) 2026 CoreyLyu76 (gta6-save-editor) and NotHGM - GNU GPL v3; NotHGM's parts also carry
# the additional terms in NOTICE. See LICENSE.
"""Entry point. Starts the local service; with --mod it runs a module in the same interpreter or executable (a packaged build has no separate python)."""
import ipaddress, os, sys, runpy

FROZEN = getattr(sys, 'frozen', False)
BASE = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(BASE, 'engine'), os.path.join(BASE, 'engine', 'workers'), os.path.join(BASE, 'vendor')):
    if p not in sys.path:
        sys.path.insert(0, p)

USAGE = """usage: savegarage [--open] [--no-browser] [--port N] [--host ADDRESS] [--allow NETWORKS]

  --open            open the source editor in your browser
  --no-browser      run only the service, without an app window or browser
  --port N          web UI port (default 7283)
  --host ADDRESS    address to serve the UI on (default 127.0.0.1, this computer only).
                    Use your computer's LAN address to open the editor from another device.
  --allow NETWORKS  comma-separated networks allowed to use the UI, e.g. 192.168.1.0/24.
                    Defaults to this computer, plus the --host address's /24 when --host is a LAN address.

The Windows installer opens a desktop window by default and chooses its own local
port. Use --no-browser for manual service settings such as --port or --host."""


def _fix_stdio():
    log = None
    if FROZEN and os.name == 'nt' and '--mod' not in sys.argv and (sys.stdout is None or sys.stderr is None):
        try:
            import desktop_startup
            log = desktop_startup.open_log()
        except OSError:
            pass
    for name in ('stdout', 'stderr'):                     # None in a windowed build without a console
        if getattr(sys, name) is None:
            setattr(sys, name, log or open(os.devnull, 'w', encoding='utf-8'))
        else:
            try:
                getattr(sys, name).reconfigure(encoding='utf-8', errors='replace')
            except Exception:
                pass


def _options(argv):
    """Turn command-line flags into the SAVEGARAGE_* settings app.py reads at import."""
    args = list(argv)
    while args:
        a = args.pop(0)
        if a in ('-h', '--help'):
            print(USAGE)
            raise SystemExit(0)
        if a in ('--open', '--no-browser'):
            if a == '--no-browser':
                os.environ['SAVEGARAGE_NO_BROWSER'] = '1'
            continue
        if a in ('--port', '--host', '--allow'):
            if not args:
                raise SystemExit('%s needs a value\n\n%s' % (a, USAGE))
            os.environ['SAVEGARAGE_' + a[2:].upper()] = args.pop(0)
            continue
        if FROZEN:                                    # launchers may add their own arguments: ignore them
            continue
        raise SystemExit('unknown option %s\n\n%s' % (a, USAGE))
    host = os.environ.get('SAVEGARAGE_HOST', '')
    if host and 'SAVEGARAGE_ALLOW' not in os.environ:
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_loopback and not ip.is_unspecified:
                os.environ['SAVEGARAGE_ALLOW'] = '127.0.0.0/8,%s' % ipaddress.ip_network('%s/24' % host, strict=False)
        except ValueError:
            raise SystemExit('--host must be an IP address, for example 192.168.1.20')


def desktop_requested(frozen, platform, argv):
    return frozen and platform == 'nt' and '--no-browser' not in argv and '--mod' not in argv


START_DUMP = 45     # seconds: a start that hasn't opened its address by then prints where it is (stack_dump_later)


def stack_dump_later(seconds=START_DUMP):
    """If this start hasn't opened its address after `seconds`, print every thread's stack to stderr once (the desktop
    apps keep it in engine.log), so a start that hangs says at which line. app.main() calls it off once the server
    listens, and bootstrap.wait_and_exit() before it waits for an update's new version. Windows app, 1.56.0 (Discord,
    10 Dec 2026): four minutes of "Starting Save Garage" and a log without a word from the engine. True when armed."""
    try:
        import faulthandler
        faulthandler.dump_traceback_later(seconds, repeat=False, file=sys.stderr)
        return True
    except Exception:                                 # no usable stderr (a windowed build): nothing to say it on
        return False


def run():
    import stdfds                       # macstdio-160: a closed or dead stdin, stdout or stderr becomes os.devnull, so
    stdfds.repair()                     # the tools started from here never inherit one (a new Python stops on it)
    _fix_stdio()
    if len(sys.argv) >= 3 and sys.argv[1] == '--mod':
        mod = sys.argv[2]
        sys.argv = [mod] + sys.argv[3:]
        runpy.run_module(mod, run_name='__main__', alter_sys=True)
    else:
        _options(sys.argv[1:])
        stack_dump_later()
        import bootstrap                # installs an update downloaded earlier, before the app's modules load
        bootstrap.run(BASE)
        if desktop_requested(FROZEN, os.name, sys.argv[1:]):
            import faulthandler          # the desktop child watches its own engine startup
            faulthandler.cancel_dump_traceback_later()
            import desktop_shell, desktop_startup
            with desktop_startup.install_guard():
                desktop_shell.run(BASE)
            return
        import app
        if FROZEN and os.name == 'nt':
            import desktop_startup
            with desktop_startup.install_guard():
                app.main()
        else:
            app.main()


if __name__ == '__main__':
    try:
        run()
    except Exception as error:
        if FROZEN and os.name == 'nt' and '--mod' not in sys.argv:
            import desktop_startup
            desktop_startup.show_error(error)
            raise SystemExit(1)
        raise
