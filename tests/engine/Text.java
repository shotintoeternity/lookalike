// What Android apps draw, asked without a browser: android.graphics.Paint measures the same samples.
//   javac -cp android.jar, then d8, then: adb shell CLASSPATH=/data/local/tmp/t.jar app_process / Text /data/local/tmp/engine /data/local/tmp/result.json
import android.graphics.Paint;
import android.graphics.Typeface;
import java.io.File;
import java.nio.file.Files;
import org.json.JSONArray;
import org.json.JSONObject;

public class Text {
    public static void main(String[] args) throws Exception {
        // An app gets the system fonts from the process it is started from. This one has to load them.
        try {
            Typeface.class.getDeclaredMethod("loadPreinstalledSystemFontMap").invoke(null);
        } catch (ReflectiveOperationException e) {
            System.out.println("system fonts: " + (e.getCause() == null ? e : e.getCause()));
        }
        JSONObject data = new JSONObject(new String(Files.readAllBytes(new File(args[0], "data.json").toPath()), "UTF-8"));
        JSONArray fonts = data.getJSONArray("fonts"), samples = data.getJSONArray("samples"), out = new JSONArray();
        double wider = data.getDouble("wider");
        String[] kinds = {"plain", "block", "label"};
        for (int i = 0; i < fonts.length(); i++) {
            JSONObject f = fonts.getJSONObject(i);
            Paint[] pens = new Paint[3];
            for (int k = 0; k < 3; k++) {
                pens[k] = new Paint();
                pens[k].setTypeface(Typeface.createFromFile(new File(args[0], f.getString("name") + "-" + kinds[k] + f.getString("suffix"))));
                pens[k].setTextSize(20);
            }
            double one = wider / f.getDouble("upem") * 20;
            JSONArray rows = new JSONArray();
            for (int j = 0; j < samples.length(); j++) {
                String t = samples.getJSONArray(j).getString(1);
                float plain = pens[0].measureText(t);
                rows.put(new JSONArray().put(Math.round((pens[1].measureText(t) - plain) / one * 10) / 10.0).put(Math.round((pens[2].measureText(t) - plain) / one * 10) / 10.0));
            }
            out.put(rows);
            System.out.println(f.getString("name"));
        }
        Files.write(new File(args[1]).toPath(), out.toString().getBytes("UTF-8"));
        System.out.println("measured " + samples.length() + " samples");
        System.exit(0);
    }
}
