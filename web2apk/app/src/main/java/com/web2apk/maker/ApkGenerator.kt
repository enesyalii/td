package com.web2apk.maker

import android.content.Context
import java.io.File

class ApkGenerator(private val context: Context) {

    fun generate(request: WebAppRequest, outputFile: File): Result<File> = runCatching {
        val templateApk = File.createTempFile("web2apk_template", ".apk", context.cacheDir)
        try {
            context.assets.open(TEMPLATE_ASSET).use { input ->
                templateApk.outputStream().use { output -> input.copyTo(output) }
            }

            ApkCustomizer(context.cacheDir).customize(
                templateApk = templateApk,
                keystore = context.assets.open(KEYSTORE_ASSET),
                keystorePassword = KEYSTORE_PASSWORD,
                keyAlias = KEY_ALIAS,
                request = request,
                outputFile = outputFile
            )
        } finally {
            templateApk.delete()
        }
    }

    companion object {
        const val TEMPLATE_ASSET = "webapp_template.apk"
        const val KEYSTORE_ASSET = "signing_keystore.p12"
        const val KEY_ALIAS = "web2apk"
        val KEYSTORE_PASSWORD: CharArray get() = "web2apk".toCharArray()
    }
}
