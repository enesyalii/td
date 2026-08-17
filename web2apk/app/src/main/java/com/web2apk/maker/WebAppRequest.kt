package com.web2apk.maker

data class WebAppRequest(
    val url: String,
    val appName: String,
    val packageSuffix: String
) {
    val packageName: String
        get() = "com.web2apk.t$packageSuffix"

    val paddedAppName: String
        get() = appName.take(APP_NAME_LENGTH).padEnd(APP_NAME_LENGTH, ' ')

    companion object {
        const val APP_NAME_LENGTH = 20
        const val TEMPLATE_PACKAGE = "com.web2apk.t00000000"
        const val TEMPLATE_APP_NAME = "Web2APK Generated  "
    }
}
