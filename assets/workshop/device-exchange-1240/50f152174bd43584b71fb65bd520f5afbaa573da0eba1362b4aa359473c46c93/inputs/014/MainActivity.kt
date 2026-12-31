package com.sgrgame.star_gate_runner

import android.app.Activity
import android.content.Intent
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.InputStream
import java.io.OutputStream

// SGR device-exchange-1240. Never request broad storage or persistent URI access.
class MainActivity : FlutterActivity() {
    private data class Request(val writing: Boolean, val file: File, val reply: MethodChannel.Result)
    private var pending: Request? = null
    private val picker = 2481

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "sgr/device_exchange")
            .setMethodCallHandler { call, reply ->
                if (call.method !in listOf("open", "save")) {
                    reply.notImplemented()
                } else if (pending != null) {
                    reply.error("busy", "Another transfer is open.", null)
                } else try {
                    val file = File(call.arguments as String).canonicalFile
                    require(file.path.startsWith(cacheDir.canonicalPath + File.separator))
                    require(file.name == "Campaign.sgrsave")
                    val writing = call.method == "save"
                    val intent = Intent(if (writing) Intent.ACTION_CREATE_DOCUMENT else Intent.ACTION_OPEN_DOCUMENT)
                    intent.addCategory(Intent.CATEGORY_OPENABLE)
                    intent.type = if (writing) "application/octet-stream" else "*/*"
                    if (writing) intent.putExtra(Intent.EXTRA_TITLE, file.name)
                    pending = Request(writing, file, reply)
                    startActivityForResult(intent, picker)
                } catch (_: Exception) {
                    pending = null
                    reply.error("picker", "Cannot open the document picker.", null)
                }
            }
    }

    private fun transfer(source: InputStream, target: OutputStream) {
        val buffer = ByteArray(65536)
        var size = 0L
        while (true) {
            val n = source.read(buffer)
            if (n < 0) break
            size += n
            require(size <= 96L * 1024 * 1024)
            target.write(buffer, 0, n)
        }
        require(size > 0)
        target.flush()
    }

    @Deprecated("Activity result bridge for FlutterActivity")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode != picker) {
            super.onActivityResult(requestCode, resultCode, data)
            return
        }
        val job = pending ?: return
        val uri = data?.data
        if (resultCode != Activity.RESULT_OK || uri == null) {
            pending = null
            job.reply.success(false)
            return
        }
        Thread {
            val ok = try {
                require(uri.scheme == "content")
                if (job.writing) {
                    job.file.inputStream().use { input ->
                        requireNotNull(contentResolver.openOutputStream(uri, "wt")).use { transfer(input, it) }
                    }
                } else {
                    require(job.file.createNewFile())
                    requireNotNull(contentResolver.openInputStream(uri)).use { input ->
                        job.file.outputStream().use { transfer(input, it) }
                    }
                }
                true
            } catch (_: Exception) {
                false
            }
            runOnUiThread {
                pending = null
                if (ok) job.reply.success(true)
                else job.reply.error("copy", "Document transfer interrupted.", null)
            }
        }.start()
    }
}
