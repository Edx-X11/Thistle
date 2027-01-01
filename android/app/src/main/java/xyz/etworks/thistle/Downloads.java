package xyz.etworks.thistle;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ContentValues;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.webkit.URLUtil;
import android.widget.Toast;

import org.mozilla.geckoview.WebResponse;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

/** Saves a file to Downloads, after asking. */
final class Downloads {
    private Downloads() { }

    static void save(Activity on, WebResponse r) {
        if (r.body == null) return;
        String type = r.headers.get("Content-Type");
        String name = URLUtil.guessFileName(r.uri, r.headers.get("Content-Disposition"), type).replaceAll("[\\\\/:*?\"<>|\\p{Cntrl}]", "_");
        new AlertDialog.Builder(on).setMessage("Download " + name + "?").setPositiveButton("Download", (d, w) -> new Thread(() -> {
            String said = "Saved " + name + " to Downloads";
            try (InputStream in = r.body) { write(on, name, type, in); } catch (IOException e) { said = "Couldn't save " + name; }
            String text = said;
            on.runOnUiThread(() -> Toast.makeText(on, text, Toast.LENGTH_LONG).show());
        }).start()).setNegativeButton("Cancel", (d, w) -> { try { r.body.close(); } catch (IOException ignored) { } }).show();
    }

    /** Something Thistle made itself, so there's nothing to ask. */
    static void keep(Activity on, String name, String type, InputStream from) {
        new Thread(() -> {
            String said = "Saved " + name + " to Downloads";
            try (InputStream in = from) { write(on, name, type, in); } catch (IOException e) { said = "Couldn't save " + name; }
            String text = said;
            on.runOnUiThread(() -> Toast.makeText(on, text, Toast.LENGTH_LONG).show());
        }).start();
    }

    private static void write(Activity on, String name, String type, InputStream in) throws IOException {
        if (Build.VERSION.SDK_INT < 29) { // older Android: the app's own Downloads folder needs no permission
            File dir = on.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
            try (OutputStream out = new FileOutputStream(new File(dir, name))) { copy(in, out); }
            return;
        }
        ContentValues v = new ContentValues();
        v.put(MediaStore.Downloads.DISPLAY_NAME, name);
        if (type != null) v.put(MediaStore.Downloads.MIME_TYPE, type.split(";")[0].trim());
        v.put(MediaStore.Downloads.IS_PENDING, 1);
        Uri to = on.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
        if (to == null) throw new IOException("no place to save");
        try (OutputStream out = on.getContentResolver().openOutputStream(to)) { copy(in, out); } catch (IOException e) { on.getContentResolver().delete(to, null, null); throw e; }
        v.clear(); v.put(MediaStore.Downloads.IS_PENDING, 0);
        on.getContentResolver().update(to, v, null, null);
    }

    private static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] b = new byte[65536];
        for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
    }
}
