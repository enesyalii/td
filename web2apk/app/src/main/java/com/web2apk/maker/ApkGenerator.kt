package com.web2apk.maker

import android.content.Context
import com.android.apksig.ApkSigner
import java.io.File
import java.io.FileOutputStream
import java.security.KeyStore
import java.security.cert.X509Certificate
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream
import org.json.JSONObject

class ApkGenerator(private val context: Context) {

    fun generate(request: WebAppRequest, outputFile: File): Result<File> {
        return runCatching {
            val templateBytes = context.assets.open(TEMPLATE_ASSET).use { it.readBytes() }
            val configJson = JSONObject()
                .put("url", request.url)
                .put("appName", request.paddedAppName)
                .toString()
                .toByteArray(Charsets.UTF_8)

            val customizedApk = customizeApk(
                templateBytes = templateBytes,
                configJson = configJson,
                request = request
            )

            outputFile.parentFile?.mkdirs()
            signApk(customizedApk, outputFile)
            outputFile
        }
    }

    private fun customizeApk(
        templateBytes: ByteArray,
        configJson: ByteArray,
        request: WebAppRequest
    ): ByteArray {
        val tempInput = File.createTempFile("web2apk_template", ".apk", context.cacheDir)
        val tempOutput = File.createTempFile("web2apk_custom", ".apk", context.cacheDir)
        try {
            tempInput.writeBytes(templateBytes)

            ZipFile(tempInput).use { zipFile ->
                ZipOutputStream(FileOutputStream(tempOutput)).use { zipOut ->
                    val entries = zipFile.entries()
                    while (entries.hasMoreElements()) {
                        val entry = entries.nextElement()
                        val entryName = entry.name
                        val data = when (entryName) {
                            CONFIG_ENTRY -> configJson
                            MANIFEST_ENTRY -> patchBinaryPayload(
                                zipFile.getInputStream(entry).readBytes(),
                                WebAppRequest.TEMPLATE_PACKAGE,
                                request.packageName
                            )
                            RESOURCES_ENTRY -> patchBinaryPayload(
                                zipFile.getInputStream(entry).readBytes(),
                                WebAppRequest.TEMPLATE_APP_NAME,
                                request.paddedAppName
                            )
                            else -> zipFile.getInputStream(entry).readBytes()
                        }

                        if (entryName.startsWith("META-INF/") &&
                            (entryName.endsWith(".SF") || entryName.endsWith(".RSA") || entryName.endsWith(".MF"))
                        ) {
                            continue
                        }

                        val newEntry = ZipEntry(entryName)
                        newEntry.method = ZipEntry.DEFLATED
                        newEntry.time = entry.time
                        zipOut.putNextEntry(newEntry)
                        zipOut.write(data)
                        zipOut.closeEntry()
                    }
                }
            }

            return tempOutput.readBytes()
        } finally {
            tempInput.delete()
            tempOutput.delete()
        }
    }

    private fun patchBinaryPayload(
        bytes: ByteArray,
        search: String,
        replace: String
    ): ByteArray {
        require(search.length == replace.length) {
            "Replacement must match template length (${search.length} != ${replace.length})"
        }

        val searchUtf8 = search.toByteArray(Charsets.UTF_8)
        val replaceUtf8 = replace.toByteArray(Charsets.UTF_8)
        val searchUtf16 = search.toByteArray(Charsets.UTF_16LE)
        val replaceUtf16 = replace.toByteArray(Charsets.UTF_16LE)

        var patched = bytes
        patched = replaceAllOccurrences(patched, searchUtf8, replaceUtf8)
        patched = replaceAllOccurrences(patched, searchUtf16, replaceUtf16)
        return patched
    }

    private fun replaceAllOccurrences(
        source: ByteArray,
        search: ByteArray,
        replace: ByteArray
    ): ByteArray {
        if (search.isEmpty()) {
            return source
        }

        val output = java.io.ByteArrayOutputStream(source.size)
        var cursor = 0
        var pos = 0
        while (pos <= source.size - search.size) {
            if (source.copyOfRange(pos, pos + search.size).contentEquals(search)) {
                output.write(source, cursor, pos - cursor)
                output.write(replace)
                cursor = pos + search.size
                pos = cursor
            } else {
                pos++
            }
        }
        output.write(source, cursor, source.size - cursor)
        return output.toByteArray()
    }

    private fun signApk(unsignedApk: ByteArray, outputFile: File) {
        val tempUnsigned = File.createTempFile("web2apk_unsigned", ".apk", context.cacheDir)
        try {
            tempUnsigned.writeBytes(unsignedApk)

            val keyStore = KeyStore.getInstance("PKCS12").apply {
                context.assets.open(KEYSTORE_ASSET).use { input ->
                    load(input, KEYSTORE_PASSWORD)
                }
            }

            val privateKey = keyStore.getKey(KEY_ALIAS, KEYSTORE_PASSWORD) as java.security.PrivateKey
            val certificates = keyStore.getCertificateChain(KEY_ALIAS)
                .map { it as X509Certificate }

            val signerConfig = ApkSigner.SignerConfig.Builder(
                KEY_ALIAS,
                privateKey,
                certificates
            ).build()

            ApkSigner.Builder(listOf(signerConfig))
                .setInputApk(tempUnsigned)
                .setOutputApk(outputFile)
                .setV1SigningEnabled(true)
                .setV2SigningEnabled(true)
                .setV3SigningEnabled(true)
                .build()
                .sign()
        } finally {
            tempUnsigned.delete()
        }
    }

    companion object {
        private const val TEMPLATE_ASSET = "webapp_template.apk"
        private const val KEYSTORE_ASSET = "signing_keystore.p12"
        private const val CONFIG_ENTRY = "assets/webapp_config.json"
        private const val MANIFEST_ENTRY = "AndroidManifest.xml"
        private const val RESOURCES_ENTRY = "resources.arsc"
        private const val KEY_ALIAS = "web2apk"
        private val KEYSTORE_PASSWORD = "web2apk".toCharArray()
    }
}
