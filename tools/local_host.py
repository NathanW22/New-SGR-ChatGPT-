"""Use the reviewed local host when the build SDK is absent."""
from pathlib import Path
import os
import platform
import shutil

def command(name):
    folder = Path(__file__).resolve().parent
    binary = folder/'sgr-host-linux-x64'
    if not shutil.which('dart') and platform.system()=='Linux' and platform.machine()=='x86_64' and binary.is_file():
        if not os.access(binary,os.X_OK):
            binary.chmod(0o700)
        return [str(binary),name]
    if not shutil.which('dart'):
        raise ValueError('Use the included Linux x64 host or install Dart')
    return ['dart',str(folder/(name+'.dart'))]
