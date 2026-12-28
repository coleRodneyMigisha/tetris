[app]
title = tetris
package.name = tetris
package.domain = com.colerodney
source.dir = .
source.include_exts = py,png
source.exclude_patterns = test*.py
version = 1.0
# pygame's Android build is 2.1.0, which needs Python 3.10 and this older python-for-android.
requirements = python3==3.10.13,hostpython3==3.10.13,pygame
p4a.branch = v2024.01.21
orientation = portrait
fullscreen = 1
icon.filename = tetris_logo.png
android.permissions =
android.api = 34
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = False
android.accept_sdk_license = True
android.release_artifact = apk

[buildozer]
log_level = 2
