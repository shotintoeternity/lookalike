// A small Android app that shows four sample lines in the font and measures every sample of tests/engine/make.py.
package invalid.example.lookalike;

import android.app.Activity;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import org.json.JSONArray;
import org.json.JSONObject;

public class Test extends Activity {
    static final String[] KINDS = {"plain", "block", "label"};

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        TextView view = new TextView(this);
        view.setPadding(60, 240, 60, 0);
        view.setTextSize(34);
        view.setTypeface(Typeface.createFromAsset(getAssets(), "LookalikeSans-Regular-real.ttf"));
        view.setText("p\u0430ypal.com\n\u0430\u0440\u0440\u04cf\u0435.com\nПривет, как дела?\npay\u200cpal");
        setContentView(view);
        new Thread(() -> {
            String result;
            try {
                result = measure();
            } catch (Exception e) {
                Log.e("Lookalike", "failed", e);
                result = "{\"error\": " + JSONObject.quote(e.toString()) + "}";
            }
            File file = new File(getFilesDir(), "result.tmp");
            try (FileOutputStream out = new FileOutputStream(file)) {
                out.write(result.getBytes("UTF-8"));
            } catch (Exception e) {
                Log.e("Lookalike", "failed", e);
            }
            file.renameTo(new File(getFilesDir(), "result.json"));  // so that nobody reads half of it
        }).start();
    }

    String measure() throws Exception {
        ByteArrayOutputStream text = new ByteArrayOutputStream();
        try (InputStream in = getAssets().open("data.json")) {
            byte[] part = new byte[65536];
            for (int n; (n = in.read(part)) > 0; ) text.write(part, 0, n);
        }
        JSONObject data = new JSONObject(text.toString("UTF-8"));
        JSONArray fonts = data.getJSONArray("fonts"), samples = data.getJSONArray("samples"), out = new JSONArray();
        for (int i = 0; i < fonts.length(); i++) {
            JSONObject f = fonts.getJSONObject(i);
            Paint[] pens = new Paint[3];
            for (int k = 0; k < 3; k++) {
                pens[k] = new Paint();
                pens[k].setTypeface(Typeface.createFromAsset(getAssets(), f.getString("name") + "-" + KINDS[k] + f.getString("suffix")));
                pens[k].setTextSize(20);
            }
            double one = data.getDouble("wider") / f.getDouble("upem") * 20;
            JSONArray rows = new JSONArray();
            for (int j = 0; j < samples.length(); j++) {
                String t = samples.getJSONArray(j).getString(1);
                float plain = pens[0].measureText(t);
                rows.put(new JSONArray().put(Math.round((pens[1].measureText(t) - plain) / one * 10) / 10.0).put(Math.round((pens[2].measureText(t) - plain) / one * 10) / 10.0));
            }
            out.put(rows);
        }
        return out.toString();
    }
}
