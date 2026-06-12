[app]
title = Digital Addiction Detector
package.name = digitaladdiction
package.domain = org.digitaladdiction
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy==2.3.0,kivymd==1.2.0,plyer,psutil
orientation = portrait
osx.python_version = 3
osx.kivy_version = 2.3.0

# Android
android.permissions = RECEIVE_BOOT_COMPLETED, VIBRATE, POST_NOTIFICATIONS, PACKAGE_USAGE_STATS
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a

# iOS
ios.kivy_ios_url = https://github.com/kivy/kivy-ios
ios.kivy_ios_branch = master

[buildozer]
log_level = 2
warn_on_root = 1
