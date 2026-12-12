# -*- mode: python ; coding: utf-8 -*-
block_cipher = None
a = Analysis(
    ['src/kakao_monitor/__main__.py'],
    pathex=['src'],
    binaries=[],
    datas=[('config.example.json', '.'), ('keywords_v2.json', '.')],
    hiddenimports=['kakao_mcp', 'kakao_mcp.controller', 'kakao_mcp.parser', 'win32gui', 'win32clipboard'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='kakao-monitor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
