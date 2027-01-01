package xyz.etworks.thistle;

import android.net.Uri;
import android.text.TextUtils;
import android.util.Base64;

import org.mozilla.geckoview.WebRequestError;

import java.nio.charset.StandardCharsets;

/** What you see when a page can't open: what happened, and what to do about it. */
final class Oops {
    private Oops() {}

    static String page(String url, WebRequestError e) {
        String host = url == null ? null : Uri.parse(url).getHost(), site = host == null ? "This page" : host, title, say;
        boolean again = true;
        switch (e.code) {
            case WebRequestError.ERROR_OFFLINE: title = "You're offline"; say = "Check your Wi-Fi or mobile data, then try again."; break;
            case WebRequestError.ERROR_UNKNOWN_HOST: title = "Can't find " + site; say = "Check the address for typos. If it's right, your connection may be down."; break;
            case WebRequestError.ERROR_NET_TIMEOUT: title = site + " took too long"; say = "It may be busy, or your connection may be slow."; break;
            case WebRequestError.ERROR_CONNECTION_REFUSED: case WebRequestError.ERROR_NET_RESET: case WebRequestError.ERROR_NET_INTERRUPT: title = site + " isn't answering"; say = "It may be down for a while. Try again in a few minutes."; break;
            case WebRequestError.ERROR_REDIRECT_LOOP: title = site + " keeps sending you in circles"; say = "Clearing browsing data in Settings sometimes helps."; break;
            case WebRequestError.ERROR_HTTPS_ONLY: title = site + " isn't encrypted"; say = "Other people on your network could read or change what you see and type there. Thistle stopped because Secure connections only is on, and you can turn it off in Settings."; break;
            case WebRequestError.ERROR_SECURITY_SSL: case WebRequestError.ERROR_SECURITY_BAD_CERT: case WebRequestError.ERROR_BAD_HSTS_CERT: title = "This may not be " + site; say = "It couldn't prove who it is, so Thistle didn't open it. If your phone's date is wrong, put that right first. Public Wi-Fi with a sign-in page can also cause this."; break;
            case WebRequestError.ERROR_MALFORMED_URI: title = "That address isn't right"; say = "Check it for typos."; again = false; break;
            case WebRequestError.ERROR_UNKNOWN_PROTOCOL: title = "Thistle can't open this kind of link"; say = "It may need another app."; again = false; break;
            default:
                if (e.category == WebRequestError.ERROR_CATEGORY_SAFEBROWSING) { title = site + " has been reported as dangerous"; say = "It may try to steal passwords or install something harmful, so Thistle didn't open it."; again = false; }
                else { title = "Can't open " + site; say = "Try again, or try another page."; }
        }
        String html = "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><meta name=color-scheme content='light dark'><title>" + TextUtils.htmlEncode(title) + "</title>"
                + "<style>body{font:17px/1.55 sans-serif;margin:0;min-height:88vh;display:grid;align-content:center;padding:32px 24px;background:#fbf3f4;color:#26151c}h1{font-size:26px;line-height:1.25;margin:0 0 12px;overflow-wrap:anywhere}p{margin:0;max-width:34em}a{display:inline-block;margin-top:28px;padding:14px 24px;border-radius:14px;background:#8f3b4f;color:#fff;font-weight:700;text-decoration:none}@media(prefers-color-scheme:dark){body{background:#160c12;color:#f3e6ea}a{background:#e7a3ad;color:#160c12}}</style>"
                + "<main><h1>" + TextUtils.htmlEncode(title) + "</h1><p>" + say + "</p>" + (again && url != null && url.matches("(?i)https?://.*") ? "<a href='" + TextUtils.htmlEncode(url) + "'>Try again</a>" : "") + "</main></html>";
        return "data:text/html;charset=utf-8;base64," + Base64.encodeToString(html.getBytes(StandardCharsets.UTF_8), Base64.NO_WRAP);
    }
}
