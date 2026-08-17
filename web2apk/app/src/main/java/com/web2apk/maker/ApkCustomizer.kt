package com.web2apk.maker

import com.android.apksig.ApkSigner
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.FilterOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.security.KeyStore
import java.security.PrivateKey
import java.security.cert.X509Certificate
import java.util.zip.CRC32
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream
import org.json.JSONObject

/**
 * Rewrites the bundled WebView template APK into a standalone app for a given website.
 *
 * Deliberately free of Android dependencies so the whole pipeline can run in a JVM unit test.
 */
class ApkCustomizer(private val workDir: File) {

    fun customize(
        templateApk: File,
        keystore: InputStream,
        keystorePassword: CharArray,
        keyAlias: String,
        request: WebAppRequest,
        outputFile: File
    ): File {
        val unsigned = File.createTempFile("web2apk_unsigned", ".apk", workDir)
        try {
            rewriteApk(templateApk, unsigned, request)
            outputFile.parentFile?.mkdirs()
            sign(unsigned, keystore, keystorePassword, keyAlias, outputFile)
            return outputFile
        } finally {
            unsigned.delete()
        }
    }

    private fun rewriteApk(templateApk: File, outputApk: File, request: WebAppRequest) {
        val configJson = JSONObject()
            .put("url", request.url)
            .put("appName", request.appName)
            .toString()
            .toByteArray(Charsets.UTF_8)

        ZipFile(templateApk).use { zip ->
            CountingOutputStream(FileOutputStream(outputApk).buffered()).use { counting ->
                ZipOutputStream(counting).use { out ->
                    val entries = zip.entries()
                    while (entries.hasMoreElements()) {
                        val entry = entries.nextElement()
                        val name = entry.name

                        if (isSignatureEntry(name)) {
                            continue
                        }

                        val data = when (name) {
                            CONFIG_ENTRY -> configJson
                            MANIFEST_ENTRY -> patch(
                                zip.readBytes(entry),
                                WebAppRequest.TEMPLATE_PACKAGE,
                                request.packageName
                            )
                            RESOURCES_ENTRY -> patch(
                                patchLabel(zip.readBytes(entry), request.paddedAppName),
                                WebAppRequest.TEMPLATE_PACKAGE,
                                request.packageName
                            )
                            else -> zip.readBytes(entry)
                        }

                        writeEntry(out, counting, name, data, entry.method == ZipEntry.STORED)
                    }
                }
            }
        }
    }

    /**
     * Android refuses to install an APK whose `resources.arsc` is compressed or unaligned
     * (targetSdk 30+), so stored entries keep their method and are padded to a 4-byte boundary.
     */
    private fun writeEntry(
        out: ZipOutputStream,
        counting: CountingOutputStream,
        name: String,
        data: ByteArray,
        stored: Boolean
    ) {
        val entry = ZipEntry(name)
        entry.time = FIXED_ENTRY_TIME

        if (stored) {
            entry.method = ZipEntry.STORED
            entry.size = data.size.toLong()
            entry.compressedSize = data.size.toLong()
            entry.crc = CRC32().apply { update(data) }.value

            val headerSize = LOCAL_HEADER_SIZE + name.toByteArray(Charsets.UTF_8).size
            val padding = ((ALIGNMENT - ((counting.count + headerSize) % ALIGNMENT)) % ALIGNMENT).toInt()
            if (padding > 0) {
                entry.setExtra(ByteArray(padding))
            }
        } else {
            entry.method = ZipEntry.DEFLATED
        }

        out.putNextEntry(entry)
        out.write(data)
        out.closeEntry()
    }

    private fun isSignatureEntry(name: String): Boolean {
        if (!name.startsWith("META-INF/")) {
            return false
        }
        val upper = name.uppercase()
        return upper.endsWith(".SF") ||
            upper.endsWith(".RSA") ||
            upper.endsWith(".DSA") ||
            upper.endsWith(".EC") ||
            upper.endsWith("MANIFEST.MF")
    }

    private fun ZipFile.readBytes(entry: ZipEntry): ByteArray =
        getInputStream(entry).use { it.readBytes() }

    /**
     * Replaces the launcher label inside the resource string pool. Entries there are prefixed with
     * their UTF-16 character count followed by their UTF-8 byte count, both of which must be
     * rewritten so names containing multi-byte characters keep the table consistent.
     */
    private fun patchLabel(resources: ByteArray, label: String): ByteArray {
        val labelBytes = label.toByteArray(Charsets.UTF_8)
        val placeholderBytes = WebAppRequest.TEMPLATE_APP_NAME.toByteArray(Charsets.UTF_8)
        check(labelBytes.size == placeholderBytes.size) {
            "Label must be ${placeholderBytes.size} UTF-8 bytes, was ${labelBytes.size}"
        }

        val byteLength = placeholderBytes.size
        val search = byteArrayOf(byteLength.toByte(), byteLength.toByte()) + placeholderBytes + 0
        val replace = byteArrayOf(label.length.toByte(), byteLength.toByte()) + labelBytes + 0

        val patched = replaceAll(resources, search, replace)
        check(!patched.contentEquals(resources)) { "Label placeholder not found in resources" }
        return patched
    }

    /**
     * Binary resource tables and manifests store string lengths alongside the characters, so a
     * replacement is only safe when it has exactly the same length as the placeholder.
     */
    private fun patch(bytes: ByteArray, search: String, replace: String): ByteArray {
        require(search.length == replace.length) {
            "Replacement '$replace' must be ${search.length} characters, was ${replace.length}"
        }

        var patched = replaceAll(bytes, search.toByteArray(Charsets.UTF_8), replace.toByteArray(Charsets.UTF_8))
        patched = replaceAll(patched, search.toByteArray(Charsets.UTF_16LE), replace.toByteArray(Charsets.UTF_16LE))
        return patched
    }

    private fun replaceAll(source: ByteArray, search: ByteArray, replace: ByteArray): ByteArray {
        if (search.isEmpty() || source.size < search.size) {
            return source
        }

        val output = ByteArrayOutputStream(source.size)
        var cursor = 0
        var pos = 0
        while (pos <= source.size - search.size) {
            if (regionMatches(source, pos, search)) {
                output.write(source, cursor, pos - cursor)
                output.write(replace)
                pos += search.size
                cursor = pos
            } else {
                pos++
            }
        }

        if (cursor == 0) {
            return source
        }

        output.write(source, cursor, source.size - cursor)
        return output.toByteArray()
    }

    private fun regionMatches(source: ByteArray, offset: Int, search: ByteArray): Boolean {
        for (i in search.indices) {
            if (source[offset + i] != search[i]) {
                return false
            }
        }
        return true
    }

    private fun sign(
        unsignedApk: File,
        keystore: InputStream,
        keystorePassword: CharArray,
        keyAlias: String,
        outputFile: File
    ) {
        val keyStore = KeyStore.getInstance("PKCS12").apply {
            keystore.use { load(it, keystorePassword) }
        }

        val privateKey = keyStore.getKey(keyAlias, keystorePassword) as PrivateKey
        val certificates = keyStore.getCertificateChain(keyAlias).map { it as X509Certificate }

        val signerConfig = ApkSigner.SignerConfig.Builder(keyAlias, privateKey, certificates).build()

        ApkSigner.Builder(listOf(signerConfig))
            .setInputApk(unsignedApk)
            .setOutputApk(outputFile)
            .setV1SigningEnabled(true)
            .setV2SigningEnabled(true)
            .setV3SigningEnabled(true)
            .build()
            .sign()
    }

    private class CountingOutputStream(out: OutputStream) : FilterOutputStream(out) {
        var count: Long = 0
            private set

        override fun write(b: Int) {
            super.write(b)
            count++
        }

        override fun write(b: ByteArray, off: Int, len: Int) {
            out.write(b, off, len)
            count += len
        }
    }

    companion object {
        const val CONFIG_ENTRY = "assets/webapp_config.json"
        const val MANIFEST_ENTRY = "AndroidManifest.xml"
        const val RESOURCES_ENTRY = "resources.arsc"

        private const val ALIGNMENT = 4
        private const val LOCAL_HEADER_SIZE = 30

        /** Fixed timestamp keeps generated APKs byte-for-byte reproducible. */
        private const val FIXED_ENTRY_TIME = 1_000_000_000_000L
    }
}
