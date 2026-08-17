package com.web2apk.maker

data class WebAppRequest(
    val url: String,
    val appName: String,
    val packageSuffix: String
) {
    val packageName: String
        get() = TEMPLATE_PACKAGE.dropLast(PACKAGE_SUFFIX_LENGTH) + packageSuffix

    /**
     * The launcher label is patched directly into `resources.arsc`, whose string pool records the
     * byte length of every entry, so the replacement must occupy exactly as many UTF-8 bytes as
     * the placeholder it overwrites.
     */
    val paddedAppName: String
        get() = fitToUtf8Length(appName, LABEL_BYTE_LENGTH)

    companion object {
        const val TEMPLATE_PACKAGE = "com.web2apk.t00000000"
        const val TEMPLATE_APP_NAME = "WEB2APKPLACEHOLDER00"
        const val PACKAGE_SUFFIX_LENGTH = 8

        val LABEL_BYTE_LENGTH = TEMPLATE_APP_NAME.toByteArray(Charsets.UTF_8).size

        /**
         * Truncates on code point boundaries so multi-byte characters are never split, then pads
         * with spaces until the value occupies exactly [byteLength] UTF-8 bytes.
         */
        fun fitToUtf8Length(value: String, byteLength: Int): String {
            val builder = StringBuilder()
            var used = 0
            var index = 0

            val trimmed = value.trim()
            while (index < trimmed.length) {
                val codePoint = trimmed.codePointAt(index)
                val charCount = Character.charCount(codePoint)
                val chunk = trimmed.substring(index, index + charCount)
                val size = chunk.toByteArray(Charsets.UTF_8).size
                if (used + size > byteLength) {
                    break
                }
                builder.append(chunk)
                used += size
                index += charCount
            }

            repeat(byteLength - used) { builder.append(' ') }
            return builder.toString()
        }
    }
}
