from setuptools import setup

APP = ['HotCornerApp.py']
DATA_FILES = ['core.py', 'config.json']
OPTIONS = {
    'argv_emulation': True,
    'plist': {
        'LSUIElement': True,  # Accesssory App (No Dock Icon)
        'CFBundleName': 'MacHotCorner',
        'CFBundleDisplayName': 'MacHotCorner',
        'CFBundleIdentifier': 'com.lokiyao.machotcorner',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0',
    },
    'packages': ['objc', 'Foundation', 'AppKit', 'Quartz'],
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
