package com.missmamy.nursery

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Color
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.net.NetworkRequest
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.webkit.WebChromeClient
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.appcompat.app.AppCompatActivity
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import com.google.android.material.floatingactionbutton.FloatingActionButton

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private lateinit var swipeRefresh: SwipeRefreshLayout
    private var connectivityManager: ConnectivityManager? = null
    private var networkCallback: ConnectivityManager.NetworkCallback? = null
    private val targetUrl = "https://nursery-trial-app-26fiyd9uqy4opldwm9c7ee.streamlit.app/?lang=ar"

    private fun isWifiConnected(): Boolean {
        val cm = getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val activeNetwork = cm.activeNetwork ?: return false
        val caps = cm.getNetworkCapabilities(activeNetwork) ?: return false
        return caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) &&
            caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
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
                    .viewerBadge_container__r5tak,
                    .styles_viewerBadge__1yB5_,
                    [data-testid="stToolbar"],
                    [data-testid="stDecoration"],
                    [data-testid="stStatusWidget"],
                    #MainMenu {
                        display: none !important;
                        visibility: hidden !important;
                        height: 0 !important;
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
            }
        }

        rootLayout.addView(swipeRefresh)
        rootLayout.addView(refreshFab)
        setContentView(rootLayout)

        registerWifiAutoRefresh()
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
