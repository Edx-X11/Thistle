package xyz.etworks.thistle;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.Intent;
import android.net.Uri;
import android.text.InputType;
import android.widget.EditText;
import android.widget.LinearLayout;

import org.mozilla.geckoview.AllowOrDeny;
import org.mozilla.geckoview.GeckoResult;
import org.mozilla.geckoview.GeckoSession;

import java.util.ArrayList;
import java.util.List;

/** The questions a page can ask: alerts, confirmations, text, sign-ins, menus and files. */
final class Prompts implements GeckoSession.PromptDelegate {
    private static final int FILES = 7;
    private final Activity on;
    private FilePrompt file;
    private GeckoResult<PromptResponse> fileResult;

    Prompts(Activity on) { this.on = on; }

    GeckoResult<Boolean> ask(String text, String yes, String no) {
        GeckoResult<Boolean> r = new GeckoResult<>();
        new AlertDialog.Builder(on).setMessage(text).setPositiveButton(yes, (d, w) -> r.complete(true)).setNegativeButton(no, (d, w) -> r.complete(false)).setOnCancelListener(d -> r.complete(false)).show();
        return r;
    }

    private EditText field(String hint, String value, boolean secret) {
        EditText e = new EditText(on);
        e.setHint(hint); e.setText(value); e.setSingleLine(true);
        e.setInputType(InputType.TYPE_CLASS_TEXT | (secret ? InputType.TYPE_TEXT_VARIATION_PASSWORD : 0));
        return e;
    }

    @Override public GeckoResult<PromptResponse> onAlertPrompt(GeckoSession s, AlertPrompt p) {
        GeckoResult<PromptResponse> r = new GeckoResult<>();
        new AlertDialog.Builder(on).setTitle(p.title).setMessage(p.message).setPositiveButton("OK", null).setOnDismissListener(d -> r.complete(p.dismiss())).show();
        return r;
    }

    @Override public GeckoResult<PromptResponse> onButtonPrompt(GeckoSession s, ButtonPrompt p) {
        return ask(p.message, "OK", "Cancel").map(yes -> p.confirm(yes ? ButtonPrompt.Type.POSITIVE : ButtonPrompt.Type.NEGATIVE));
    }

    @Override public GeckoResult<PromptResponse> onBeforeUnloadPrompt(GeckoSession s, BeforeUnloadPrompt p) {
        return ask("Leave this page? Changes you made may not be saved.", "Leave", "Stay").map(yes -> p.confirm(yes ? AllowOrDeny.ALLOW : AllowOrDeny.DENY));
    }

    @Override public GeckoResult<PromptResponse> onRepostConfirmPrompt(GeckoSession s, RepostConfirmPrompt p) {
        return ask("Send the form again? If you were buying something, that could buy it twice.", "Send again", "Don't").map(yes -> p.confirm(yes ? AllowOrDeny.ALLOW : AllowOrDeny.DENY));
    }

    @Override public GeckoResult<PromptResponse> onTextPrompt(GeckoSession s, TextPrompt p) {
        GeckoResult<PromptResponse> r = new GeckoResult<>();
        EditText e = field("", p.defaultValue, false);
        new AlertDialog.Builder(on).setTitle(p.title).setMessage(p.message).setView(e).setPositiveButton("OK", (d, w) -> r.complete(p.confirm(e.getText().toString()))).setNegativeButton("Cancel", (d, w) -> r.complete(p.dismiss())).setOnCancelListener(d -> r.complete(p.dismiss())).show();
        return r;
    }

    @Override public GeckoResult<PromptResponse> onAuthPrompt(GeckoSession s, AuthPrompt p) {
        GeckoResult<PromptResponse> r = new GeckoResult<>();
        boolean only = (p.authOptions.flags & AuthPrompt.AuthOptions.Flags.ONLY_PASSWORD) != 0;
        LinearLayout box = new LinearLayout(on);
        box.setOrientation(LinearLayout.VERTICAL);
        EditText user = field("Username", p.authOptions.username, false), pass = field("Password", "", true);
        if (!only) box.addView(user);
        box.addView(pass);
        new AlertDialog.Builder(on).setTitle("Sign in").setMessage(p.message).setView(box)
                .setPositiveButton("Sign in", (d, w) -> r.complete(only ? p.confirm(pass.getText().toString()) : p.confirm(user.getText().toString(), pass.getText().toString())))
                .setNegativeButton("Cancel", (d, w) -> r.complete(p.dismiss())).setOnCancelListener(d -> r.complete(p.dismiss())).show();
        return r;
    }

    private static void flatten(ChoicePrompt.Choice[] from, String group, List<ChoicePrompt.Choice> out, List<String> names) {
        for (ChoicePrompt.Choice c : from) {
            if (c.items != null) flatten(c.items, c.label + ": ", out, names);
            else if (!c.separator && !c.disabled) { out.add(c); names.add(group + c.label); }
        }
    }

    @Override public GeckoResult<PromptResponse> onChoicePrompt(GeckoSession s, ChoicePrompt p) {
        GeckoResult<PromptResponse> r = new GeckoResult<>();
        List<ChoicePrompt.Choice> all = new ArrayList<>();
        List<String> names = new ArrayList<>();
        flatten(p.choices, "", all, names);
        String[] text = names.toArray(new String[0]);
        AlertDialog.Builder b = new AlertDialog.Builder(on).setOnCancelListener(d -> r.complete(p.dismiss()));
        if (p.type == ChoicePrompt.Type.MULTIPLE) {
            boolean[] ticked = new boolean[all.size()];
            for (int i = 0; i < ticked.length; i++) ticked[i] = all.get(i).selected;
            b.setMultiChoiceItems(text, ticked, (d, i, x) -> ticked[i] = x).setPositiveButton("Done", (d, w) -> {
                List<String> ids = new ArrayList<>();
                for (int i = 0; i < ticked.length; i++) if (ticked[i]) ids.add(all.get(i).id);
                r.complete(p.confirm(ids.toArray(new String[0])));
            });
        } else {
            int at = -1;
            for (int i = 0; i < all.size(); i++) if (all.get(i).selected) at = i;
            b.setSingleChoiceItems(text, at, (d, i) -> { r.complete(p.confirm(all.get(i))); ((AlertDialog) d).setOnCancelListener(null); d.dismiss(); });
        }
        b.show();
        return r;
    }

    @Override public GeckoResult<PromptResponse> onFilePrompt(GeckoSession s, FilePrompt p) {
        if (fileResult != null) fileResult.complete(file.dismiss());
        file = p; fileResult = new GeckoResult<>();
        Intent i = new Intent(Intent.ACTION_GET_CONTENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.type == FilePrompt.Type.MULTIPLE);
        GeckoResult<PromptResponse> r = fileResult;
        try { on.startActivityForResult(i, FILES); } catch (android.content.ActivityNotFoundException e) { fileResult = null; r.complete(p.dismiss()); }
        return r;
    }

    void picked(int code, Intent data) {
        if (code != FILES || fileResult == null) return;
        List<Uri> uris = new ArrayList<>();
        if (data != null) {
            ClipData c = data.getClipData();
            if (c != null) for (int i = 0; i < c.getItemCount(); i++) uris.add(c.getItemAt(i).getUri());
            else if (data.getData() != null) uris.add(data.getData());
        }
        fileResult.complete(uris.isEmpty() ? file.dismiss() : file.type == FilePrompt.Type.MULTIPLE ? file.confirm(on, uris.toArray(new Uri[0])) : file.confirm(on, uris.get(0)));
        fileResult = null;
    }
}
