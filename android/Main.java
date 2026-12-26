// The paste checker as an Android app. Text comes in by sharing it, from the menu over selected text, or by pasting.
// Android apps give a font one word at a time, so real short words get blocks there. This page is drawn by the
// phone's browser engine, which shapes whole lines.
package invalid.example.lookalike.check;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import java.io.ByteArrayInputStream;
import org.json.JSONObject;

public class Main extends Activity {
    static final String PAGE = "file:///android_asset/check.html";
    static final int LIMIT = 200001; // the page reads one character less, and says so when there is more
    private WebView web;
    private boolean ready;
    private String waiting, problem = "";

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowContentAccess(false);
        s.setAllowFileAccess(false); // the page itself is inside the app, which this does not cover
        s.setBlockNetworkLoads(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return true; // nothing on the page leads anywhere
            }

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                String url = r.getUrl().toString();
                return url.equals(PAGE) || url.startsWith("data:") ? null : new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                ready = true;
                give();
            }
        });
        // Newer phones draw apps behind the status bar and the keyboard.
        FrameLayout room = new FrameLayout(this);
        room.addView(web);
        room.setOnApplyWindowInsetsListener((v, in) -> {
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            }
            v.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(), in.getSystemWindowInsetRight(), in.getSystemWindowInsetBottom());
            return in.consumeSystemWindowInsets();
        });
        setContentView(room);
        // Opened again from the list of recent apps, it must not bring back an old message.
        if ((getIntent().getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) take(getIntent());
        web.loadUrl(PAGE);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        take(intent);
        give();
    }

    /** Text that another app sent. */
    private void take(Intent intent) {
        String action = intent.getAction();
        boolean selected = Intent.ACTION_PROCESS_TEXT.equals(action);
        if (!selected && !Intent.ACTION_SEND.equals(action)) return;
        CharSequence text = null;
        try {
            text = intent.getCharSequenceExtra(selected ? Intent.EXTRA_PROCESS_TEXT : Intent.EXTRA_TEXT);
        } catch (RuntimeException e) {
            // Another app can send something that cannot be unpacked.
        }
        // Always replace what is on the screen, or its answer would seem to be about the new text.
        problem = text == null || text.length() == 0 ? "No text came with that. Copy the text and paste it here." : "";
        // The page counts a line break as one character, so make it one before cutting.
        String all = text == null ? "" : text.toString().replace("\r\n", "\n").replace('\r', '\n');
        waiting = all.substring(0, Math.min(all.length(), LIMIT));
    }

    private void give() {
        if (!ready || waiting == null) return;
        // Quoted as a JSON string, so the text cannot run as code.
        String quoted = JSONObject.quote(waiting).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029");
        waiting = null;
        web.evaluateJavascript("receive(" + quoted + ", " + JSONObject.quote(problem) + ")", null);
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
