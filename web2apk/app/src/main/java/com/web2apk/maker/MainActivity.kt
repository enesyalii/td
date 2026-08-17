package com.web2apk.maker

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.FileProvider
import androidx.core.view.isVisible
import com.google.android.material.snackbar.Snackbar
import com.web2apk.maker.databinding.ActivityMainBinding
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private val executor = Executors.newSingleThreadExecutor()
    private var latestApk: File? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        binding.urlInput.setText("https://example.com")
        binding.appNameInput.setText("My Website App")

        binding.generateButton.setOnClickListener { generateApk() }
        binding.shareButton.setOnClickListener { shareLatestApk() }
        binding.installButton.setOnClickListener { installLatestApk() }
    }

    override fun onDestroy() {
        executor.shutdownNow()
        super.onDestroy()
    }

    private fun generateApk() {
        val url = binding.urlInput.text?.toString()?.trim().orEmpty()
        val appName = binding.appNameInput.text?.toString()?.trim().orEmpty()

        if (url.isBlank()) {
            binding.urlLayout.error = getString(R.string.error_url_required)
            return
        }
        binding.urlLayout.error = null

        if (!url.startsWith("http://") && !url.startsWith("https://")) {
            binding.urlLayout.error = getString(R.string.error_url_scheme)
            return
        }

        if (appName.isBlank()) {
            binding.appNameLayout.error = getString(R.string.error_name_required)
            return
        }
        binding.appNameLayout.error = null

        val packageSuffix = buildPackageSuffix(url, appName)
        val request = WebAppRequest(url = url, appName = appName, packageSuffix = packageSuffix)
        val outputFile = File(cacheDir, "generated_apks/${safeFileName(appName)}.apk")

        setLoading(true)
        binding.statusText.text = getString(R.string.status_building, request.packageName)

        executor.execute {
            val result = ApkGenerator(this).generate(request, outputFile)
            runOnUiThread {
                setLoading(false)
                result.onSuccess { apk ->
                    latestApk = apk
                    binding.resultCard.isVisible = true
                    binding.statusText.text = getString(
                        R.string.status_success,
                        apk.absolutePath,
                        request.packageName
                    )
                    binding.shareButton.isEnabled = true
                    binding.installButton.isEnabled = true
                    Snackbar.make(binding.root, R.string.apk_ready, Snackbar.LENGTH_LONG).show()
                }.onFailure { error ->
                    binding.resultCard.isVisible = true
                    binding.statusText.text = getString(R.string.status_failed, error.message ?: "Unknown error")
                    binding.shareButton.isEnabled = false
                    binding.installButton.isEnabled = false
                    Toast.makeText(this, R.string.apk_failed, Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun shareLatestApk() {
        val apk = latestApk ?: return
        val uri = FileProvider.getUriForFile(this, "${packageName}.fileprovider", apk)
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "application/vnd.android.package-archive"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        startActivity(Intent.createChooser(intent, getString(R.string.share_apk)))
    }

    private fun installLatestApk() {
        val apk = latestApk ?: return
        val uri = FileProvider.getUriForFile(this, "${packageName}.fileprovider", apk)
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        startActivity(intent)
    }

    private fun setLoading(loading: Boolean) {
        binding.generateButton.isEnabled = !loading
        binding.progressBar.isVisible = loading
    }

    private fun buildPackageSuffix(url: String, appName: String): String {
        val digest = MessageDigest.getInstance("SHA-256")
            .digest("$url|$appName".toByteArray())
        return digest.take(4).joinToString("") { "%02x".format(it) }
    }

    private fun safeFileName(appName: String): String {
        return appName.lowercase()
            .replace(Regex("[^a-z0-9]+"), "_")
            .trim('_')
            .ifBlank { "web_app" }
    }
}
