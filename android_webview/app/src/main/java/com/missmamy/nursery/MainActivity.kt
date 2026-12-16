package com.missmamy.nursery

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import com.google.android.material.floatingactionbutton.FloatingActionButton
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private lateinit var swipeRefresh: SwipeRefreshLayout
    private var connectivityManager: ConnectivityManager? = null
    private var networkCallback: ConnectivityManager.NetworkCallback? = null
    private var updatePromptShown = false

    private val targetUrl = "https://nursery-trial-app-26fiyd9uqy4opldwm9c7ee.streamlit.app/?lang=ar"
    private val versionJsonUrl = "https://raw.githubusercontent.com/batoulnassar697-sys/nursery-trial-app/main/version.json"

    
    private fun getCurrentVersionCode(): Int {
        return try {
            val pInfo = if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.TIRAMISU) {
                packageManager.getPackageInfo(packageName, android.content.pm.PackageManager.PackageInfoFlags.of(0))
            } else {
                @Suppress("DEPRECATION")
                packageManager.getPackageInfo(packageName, 0)
            }
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.P) {
                pInfo.longVersionCode.toInt()
            } else {
                @Suppress("DEPRECATION")
                pInfo.versionCode
            }
        } catch (_: Exception) {
            1
        }
    }

    private fun isWifiConnected(): Boolean {
        val cm = getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val activeNetwork = cm.activeNetwork ?: return false
        val caps = cm.getNetworkCapabilities(activeNetwork) ?: return false
        return caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) &&
            caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
    }

    private fun checkForApkUpdateOnWifi() {
        if (!isWifiConnected() || updatePromptShown) return

        Thread {
            try {
                val conn = (URL(versionJsonUrl).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 6000
                    readTimeout = 6000
                    requestMethod = "GET"
                }
                if (conn.responseCode == HttpURLConnection.HTTP_OK) {
                    val body = conn.inputStream.bufferedReader().use { it.readText() }
                    val json = JSONObject(body)
                    val remoteCode = json.optInt("versionCode", getCurrentVersionCode())
                    val apkUrl = json.optString("apk_url", "").trim()

                    if (remoteCode > getCurrentVersionCode() && apkUrl.startsWith("http")) {
                        runOnUiThread {
                            if (!updatePromptShown) {
                                updatePromptShown = true
                                Toast.makeText(
                                    this,
                                    "يوجد تحديث جديد للتطبيق على Wi-Fi، جاري فتح التحميل...",
                                    Toast.LENGTH_LONG
                                ).show()
                                val intent = Intent(Intent.ACTION_VIEW, Uri.parse(apkUrl))
                                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                                startActivity(intent)
                            }
                        }
                    }
                }
                conn.disconnect()
            } catch (_: Exception) {
            }
        }.start()
    }

    private fun injectCleanAppCss(view: WebView?) {
        val css = """
            (function() {
                var styleId = 'miss-mamy-clean-app-style';
                if (document.getElementById(styleId)) return;
                var style = document.createElement('style');
                style.id = styleId;
                style.innerHTML = `
                    header[data-testid="stHeader"],
                    footer,
                    [data-testid="stToolbar"],
                    [data-testid="stDecoration"],
                    [data-testid="stStatusWidget"],
                    [class*="viewerBadge"],
                    a[href*="github.com"],
                    #MainMenu {
                        display: none !important;
                        visibility: hidden !important;
                        height: 0 !important;
                        opacity: 0 !important;
                        pointer-events: none !important;
                    }
                    .stApp, [data-testid="stAppViewContainer"], .main, .block-container {
                        background-color: #FFFFFF !important;
                        color: #1F2937 !important;
                        padding-top: 0.75rem !important;
                    }
                    [data-testid="stVerticalBlockBorderWrapper"],
                    [data-testid="stExpander"],
                    [data-testid="stForm"],
                    [data-testid="stMetric"],
                    [data-testid="stAlert"],
                    .stDataFrame,
                    div[class*="card"],
                    div[class*="box"] {
                        background-color: #FAF6F0 !important;
                        color: #1F2937 !important;
                        border-color: #E8DFD1 !important;
                    }
                    input, textarea, select, [data-baseweb="input"] > div, [data-baseweb="select"] > div {
                        background-color: #FFFFFF !important;
                        color: #1F2937 !important;
                        border-color: #E2D8C8 !important;
                    }
                `;
                document.head.appendChild(style);
            })();
        """.trimIndent()
        view?.evaluateJavascript(css, null)
    }

    private fun registerWifiAutoRefresh() {
        val cm = getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        connectivityManager = cm
        val request = NetworkRequest.Builder()
            .addTransportType(NetworkCapabilities.TRANSPORT_WIFI)
            .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
            .build()

        val cb = object : ConnectivityManager.NetworkCallback() {
            override fun onAvailable(network: Network) {
                runOnUiThread {
                    if (::webView.isInitialized && isWifiConnected()) {
                        swipeRefresh.isRefreshing = true
                        webView.settings.cacheMode = WebSettings.LOAD_DEFAULT
                        webView.reload()
                        checkForApkUpdateOnWifi()
                    }
                }
            }
        }
        networkCallback = cb
        try {
            cm.registerNetworkCallback(request, cb)
        } catch (_: Exception) {
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val rootLayout = FrameLayout(this).apply {
            setBackgroundColor(Color.WHITE)
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
        }

        swipeRefresh = SwipeRefreshLayout(this).apply {
            setBackgroundColor(Color.WHITE)
            setColorSchemeColors(Color.parseColor("#0284C7"))
            setProgressBackgroundColorSchemeColor(Color.parseColor("#FAF6F0"))
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        }

        webView = WebView(this).apply {
            setBackgroundColor(Color.WHITE)
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.databaseEnabled = true
            settings.cacheMode = if (isWifiConnected()) WebSettings.LOAD_DEFAULT else WebSettings.LOAD_CACHE_ELSE_NETWORK
            settings.mediaPlaybackRequiresUserGesture = false
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW

            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    swipeRefresh.isRefreshing = false
                    injectCleanAppCss(view)
                }
            }
            webChromeClient = WebChromeClient()
            loadUrl(targetUrl)
        }

        swipeRefresh.setOnRefreshListener {
            webView.settings.cacheMode = WebSettings.LOAD_DEFAULT
            webView.reload()
            checkForApkUpdateOnWifi()
        }
        swipeRefresh.addView(webView)

        val refreshFab = FloatingActionButton(this).apply {
            contentDescription = "تحديث"
            setImageResource(android.R.drawable.ic_popup_sync)
            backgroundTintList = android.content.res.ColorStateList.valueOf(Color.parseColor("#0284C7"))
            imageTintList = android.content.res.ColorStateList.valueOf(Color.WHITE)
            val params = FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply {
                gravity = Gravity.BOTTOM or Gravity.START
                val margin = (18 * resources.displayMetrics.density).toInt()
                setMargins(margin, margin, margin, margin)
            }
            layoutParams = params
            setOnClickListener {
                swipeRefresh.isRefreshing = true
                webView.settings.cacheMode = WebSettings.LOAD_DEFAULT
                webView.reload()
                checkForApkUpdateOnWifi()
            }
        }

        rootLayout.addView(swipeRefresh)
        rootLayout.addView(refreshFab)
        setContentView(rootLayout)

        registerWifiAutoRefresh()
        checkForApkUpdateOnWifi()
    }

    override fun onDestroy() {
        networkCallback?.let { cb ->
            try {
                connectivityManager?.unregisterNetworkCallback(cb)
            } catch (_: Exception) {
            }
        }
        super.onDestroy()
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        if (::webView.isInitialized && webView.canGoBack()) {
            webView.goBack()
        } else {
            @Suppress("DEPRECATION")
            super.onBackPressed()
        }
    }
}
