package xyz.etworks.thistle;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.widget.Toast;

import java.net.URISyntaxException;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/** Links that belong to another app: email, phone numbers, maps and the rest. */
final class Links {
    private static final List<String> OURS = Arrays.asList("http", "https", "about", "data", "blob", "javascript", "moz-extension", "resource", "view-source", "wss", "ws", "file", "content", "chrome");
    private static final List<String> PLAIN = Arrays.asList("mailto", "tel", "sms", "smsto");

    private Links() {}

    private static String scheme(String url) { int i = url.indexOf(':'); return i < 1 ? "" : url.substring(0, i).toLowerCase(Locale.ROOT); }

    static boolean elsewhere(String url) { String s = scheme(url); return !s.isEmpty() && !OURS.contains(s); }

    /** Opens it in the app that understands it. Anything but email and phone links asks first. */
    static void open(Activity on, Prompts prompts, String url, boolean pressed, java.util.function.Consumer<String> here) {
        Intent i;
        try {
            i = "intent".equals(scheme(url)) ? Intent.parseUri(url, Intent.URI_INTENT_SCHEME) : new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        } catch (URISyntaxException e) { return; }
        String instead = i.getStringExtra("browser_fallback_url");
        Uri to = i.getData();
        // a page may only ask for what an app offers to browsers, never pick a screen or hand over files
        if (!Intent.ACTION_VIEW.equals(i.getAction()) && !Intent.ACTION_SENDTO.equals(i.getAction()) || to != null && ("file".equals(to.getScheme()) || "content".equals(to.getScheme()))) return;
        i.addCategory(Intent.CATEGORY_BROWSABLE); i.setComponent(null); i.setSelector(null); i.setClipData(null);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        Runnable go = () -> {
            try { on.startActivity(i); } catch (ActivityNotFoundException | SecurityException e) {
                if (instead != null && instead.matches("(?i)https?://.*")) here.accept(instead);
                else Toast.makeText(on, "mailto".equals(scheme(url)) ? "There's no email app to open this." : "There's no app to open this.", Toast.LENGTH_LONG).show();
            }
        };
        if (pressed && PLAIN.contains(scheme(url))) go.run();
        else prompts.ask("Open this link in another app?", "Open", "Stay here").accept(yes -> { if (Boolean.TRUE.equals(yes)) go.run(); else if (instead != null && instead.matches("(?i)https?://.*")) here.accept(instead); });
    }
}
