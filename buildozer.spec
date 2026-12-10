[app]
title = Gopal Send
package.name = gopalsend
package.domain = org.gopal
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 0.9
requirements = python3,kivy,openssl,pyjnius,android
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,REQUEST_INSTALL_PACKAGES,READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO,MANAGE_EXTERNAL_STORAGE,CHANGE_WIFI_MULTICAST_STATE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
p4a.branch = v2024.01.21
android.ndk = 25b
android.ndk_api = 24
android.skip_update = False
android.build_tools_version = 34.0.0
android.gradle_dependencies = androidx.core:core:1.9.0
android.add_resources = res_xml
android.enable_androidx = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
