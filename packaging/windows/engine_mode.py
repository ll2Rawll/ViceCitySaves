"""PyInstaller runtime hook for service-only launches of ViceCityEngine.exe."""
import sys

# Even a direct launch of the private executable must bypass the legacy host.
# Worker modules own their argument lists, including everything after --mod.
if sys.argv[1:2] != ['--mod'] and '--no-browser' not in sys.argv[1:]:
    sys.argv.insert(1, '--no-browser')
