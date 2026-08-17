package com.web2apk.maker

import com.android.apksig.ApkVerifier
import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/**
 * Exercises the real generation pipeline against the bundled template so packaging
 * regressions are caught without an Android device.
 */
class ApkCustomizerTest {

    @get:Rule
    val temporaryFolder = TemporaryFolder()

    private lateinit var assetsDir: File
    private lateinit var templateApk: File
    private lateinit var keystore: File

    @Before
    fun setUp() {
        assetsDir = File("src/main/assets")
        templateApk = File(assetsDir, ApkGenerator.TEMPLATE_ASSET)
        keystore = File(assetsDir, ApkGenerator.KEYSTORE_ASSET)

        assertTrue(
            "Template APK missing; run the :template:assembleRelease task first",
            templateApk.isFile
        )
        assertTrue("Signing keystore missing; run build.sh first", keystore.isFile)
    }

    private fun generate(
        url: String = "https://news.ycombinator.com",
        appName: String = "Hacker News",
        suffix: String = "a1b2c3d4"
    ): File {
        val output = File(temporaryFolder.newFolder(), "generated.apk")
        return ApkCustomizer(temporaryFolder.newFolder()).customize(
            templateApk = templateApk,
            keystore = keystore.inputStream(),
            keystorePassword = ApkGenerator.KEYSTORE_PASSWORD,
            keyAlias = ApkGenerator.KEY_ALIAS,
            request = WebAppRequest(url = url, appName = appName, packageSuffix = suffix),
            outputFile = output
        )
    }

    @Test
    fun `generated apk keeps resources arsc uncompressed and aligned`() {
        val apk = generate()

        ZipFile(apk).use { zip ->
            val entry = zip.getEntry(ApkCustomizer.RESOURCES_ENTRY)
            assertNotNull("resources.arsc missing from generated APK", entry)
            assertEquals(
                "resources.arsc must stay STORED or Android rejects the install",
                ZipEntry.STORED,
                entry.method
            )
        }

        assertEquals(
            "resources.arsc must start on a 4-byte boundary",
            0L,
            dataOffsetOf(apk, ApkCustomizer.RESOURCES_ENTRY) % 4
        )
    }

    @Test
    fun `generated apk carries the requested url and app name`() {
        val apk = generate(url = "https://example.org/start", appName = "Example App")

        val config = ZipFile(apk).use { zip ->
            val entry = zip.getEntry(ApkCustomizer.CONFIG_ENTRY)
            JSONObject(zip.getInputStream(entry).bufferedReader().use { it.readText() })
        }

        assertEquals("https://example.org/start", config.getString("url"))
        assertEquals("Example App", config.getString("appName"))
    }

    @Test
    fun `generated apk uses a unique package name`() {
        val apk = generate(suffix = "deadbeef")
        val manifest = readEntry(apk, ApkCustomizer.MANIFEST_ENTRY)

        assertTrue(
            "Patched package name missing from manifest",
            containsUtf16(manifest, "com.web2apk.tdeadbeef")
        )
        assertTrue(
            "Template package name still present in manifest",
            !containsUtf16(manifest, WebAppRequest.TEMPLATE_PACKAGE)
        )
    }

    @Test
    fun `generated apk replaces the launcher label placeholder`() {
        val apk = generate(appName = "Hacker News")
        val resources = readEntry(apk, ApkCustomizer.RESOURCES_ENTRY)

        assertTrue(
            "Placeholder label survived patching",
            !containsUtf8(resources, WebAppRequest.TEMPLATE_APP_NAME)
        )
        assertTrue(
            "Requested label missing from resources",
            containsUtf8(resources, "Hacker News")
        )
    }

    @Test
    fun `generated apk passes apk signature verification`() {
        val apk = generate()

        val result = ApkVerifier.Builder(apk)
            .setMinCheckedPlatformVersion(24)
            .build()
            .verify()

        assertTrue("APK signature invalid: ${result.errors}", result.isVerified)
        assertTrue(
            "No modern signature scheme verified",
            result.isVerifiedUsingV2Scheme || result.isVerifiedUsingV3Scheme
        )
    }

    @Test
    fun `generated apk keeps a v1 signature for older platforms`() {
        val apk = generate()

        ZipFile(apk).use { zip ->
            assertNotNull("v1 manifest missing", zip.getEntry("META-INF/MANIFEST.MF"))
        }
    }

    @Test
    fun `long app names are truncated to the placeholder length`() {
        val apk = generate(appName = "An Extremely Long Application Name")
        val resources = readEntry(apk, ApkCustomizer.RESOURCES_ENTRY)

        assertTrue(
            "Truncated label missing from resources",
            containsUtf8(resources, "An Extremely Long Ap")
        )
    }

    /**
     * Multi-byte labels are the case most likely to corrupt the resource table, because the
     * string pool stores character and byte counts separately.
     */
    @Test
    fun `non ascii app names keep the resource table byte length intact`() {
        val templateSize = readEntry(templateApk, ApkCustomizer.RESOURCES_ENTRY).size
        val apk = generate(appName = "Günlük Haberler")
        val resources = readEntry(apk, ApkCustomizer.RESOURCES_ENTRY)

        assertEquals(
            "resources.arsc changed size, offsets would be corrupt",
            templateSize,
            resources.size
        )
        assertTrue("Unicode label missing from resources", containsUtf8(resources, "Günlük Haberler"))
    }

    @Test
    fun `app names are fitted to an exact utf8 byte length`() {
        val ascii = WebAppRequest(url = "https://a.com", appName = "Short", packageSuffix = "00000001")
        val unicode = WebAppRequest(url = "https://a.com", appName = "Günlük", packageSuffix = "00000002")
        val emoji = WebAppRequest(url = "https://a.com", appName = "News 🚀 Daily", packageSuffix = "00000003")

        listOf(ascii, unicode, emoji).forEach { request ->
            assertEquals(
                "Label for '${request.appName}' has the wrong byte length",
                WebAppRequest.LABEL_BYTE_LENGTH,
                request.paddedAppName.toByteArray(Charsets.UTF_8).size
            )
        }
    }

    private fun readEntry(apk: File, name: String): ByteArray =
        ZipFile(apk).use { zip -> zip.getInputStream(zip.getEntry(name)).use { it.readBytes() } }

    private fun containsUtf16(haystack: ByteArray, needle: String): Boolean =
        indexOf(haystack, needle.toByteArray(Charsets.UTF_16LE)) >= 0

    private fun containsUtf8(haystack: ByteArray, needle: String): Boolean =
        indexOf(haystack, needle.toByteArray(Charsets.UTF_8)) >= 0

    private fun indexOf(source: ByteArray, search: ByteArray): Int {
        outer@ for (i in 0..source.size - search.size) {
            for (j in search.indices) {
                if (source[i + j] != search[j]) continue@outer
            }
            return i
        }
        return -1
    }

    /** Resolves where an entry's payload actually starts, which is what alignment applies to. */
    private fun dataOffsetOf(apk: File, entryName: String): Long {
        val bytes = apk.readBytes()
        val nameBytes = entryName.toByteArray(Charsets.UTF_8)

        var offset = 0
        while (offset < bytes.size - 30) {
            val signature = readInt(bytes, offset)
            if (signature == LOCAL_HEADER_SIGNATURE) {
                val nameLength = readShort(bytes, offset + 26)
                val extraLength = readShort(bytes, offset + 28)
                if (nameLength == nameBytes.size) {
                    val candidate = bytes.copyOfRange(offset + 30, offset + 30 + nameLength)
                    if (candidate.contentEquals(nameBytes)) {
                        return (offset + 30 + nameLength + extraLength).toLong()
                    }
                }
            }
            offset++
        }
        throw AssertionError("Local header for $entryName not found")
    }

    private fun readInt(bytes: ByteArray, offset: Int): Int =
        (bytes[offset].toInt() and 0xFF) or
            ((bytes[offset + 1].toInt() and 0xFF) shl 8) or
            ((bytes[offset + 2].toInt() and 0xFF) shl 16) or
            ((bytes[offset + 3].toInt() and 0xFF) shl 24)

    private fun readShort(bytes: ByteArray, offset: Int): Int =
        (bytes[offset].toInt() and 0xFF) or ((bytes[offset + 1].toInt() and 0xFF) shl 8)

    private companion object {
        const val LOCAL_HEADER_SIGNATURE = 0x04034b50
    }
}
