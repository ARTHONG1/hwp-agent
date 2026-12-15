"""Choose a known, already registered Hancom path module. Never register a DLL."""
import os,re,winreg
from pathlib import Path

def detect():
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,r'HWPFrame.HwpObject\CLSID'):pass
    except OSError:return '', 'Hancom COM not found'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\HNC\HwpAutomation\Modules') as key:
            for n in ('FilePathCheckerModule','FilePathCheckerModuleExample'):
                try:p=winreg.QueryValueEx(key,n)[0]
                except OSError:continue
                if isinstance(p,str) and Path(p).is_file():return n,'registered'
    except OSError:pass
    return '', 'No supported pre-registered Hancom file-path module'

def configure():
    name,reason=detect()
    path=Path(__file__).with_name('native.cmd')
    path.write_text('@set "HWP_FILEPATH_MODULE='+name+'"\n',encoding='ascii')
    os.environ['HWP_FILEPATH_MODULE']=name
    return name,reason
