package com.smallpotatostuff.newbaby;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.accounts.AccountManager;
import android.content.SharedPreferences;
import androidx.core.content.FileProvider;
import java.io.File;
import java.io.FileOutputStream;
import android.net.Uri;
import android.util.Base64;
import androidx.activity.result.ActivityResult;
import androidx.documentfile.provider.DocumentFile;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Read-only access to one folder the person picks (Storage Access Framework).
 * The folder grant is persisted, so the app can rescan it whenever Reports opens.
 */
@CapacitorPlugin(name = "FolderWatch")
public class FolderWatchPlugin extends Plugin {

    private static final long MAX_BYTES = 14L * 1024 * 1024;
    private final ExecutorService io = Executors.newSingleThreadExecutor();

    @PluginMethod
    public void pickFolder(PluginCall call) {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        startActivityForResult(call, intent, "onFolderPicked");
    }

    @ActivityCallback
    private void onFolderPicked(PluginCall call, ActivityResult result) {
        if (call == null) return;
        Intent data = result.getData();
        if (result.getResultCode() != Activity.RESULT_OK || data == null || data.getData() == null) {
            call.reject("cancelled");
            return;
        }
        Uri uri = data.getData();
        try {
            getContext().getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
        } catch (Exception ignored) {
        }
        DocumentFile dir = DocumentFile.fromTreeUri(getContext(), uri);
        JSObject ret = new JSObject();
        ret.put("uri", uri.toString());
        ret.put("name", dir != null && dir.getName() != null ? dir.getName() : "Folder");
        call.resolve(ret);
    }

    @PluginMethod
    public void list(PluginCall call) {
        final String u = call.getString("uri");
        if (u == null) {
            call.reject("no-uri");
            return;
        }
        io.execute(() -> {
            try {
                DocumentFile dir = DocumentFile.fromTreeUri(getContext(), Uri.parse(u));
                if (dir == null || !dir.canRead()) {
                    call.reject("no-access");
                    return;
                }
                JSArray files = new JSArray();
                addFiles(dir, files, 0, "");
                JSObject ret = new JSObject();
                ret.put("name", dir.getName() != null ? dir.getName() : "Folder");
                ret.put("files", files);
                call.resolve(ret);
            } catch (SecurityException e) {
                call.reject("no-access");
            } catch (Exception e) {
                call.reject("list-failed: " + e.getMessage());
            }
        });
    }

    private void addFiles(DocumentFile dir, JSArray out, int depth, String folder) {
        DocumentFile[] items = dir.listFiles();
        for (DocumentFile f : items) {
            if (f.isDirectory()) {
                if (depth < 1) addFiles(f, out, depth + 1, f.getName() != null ? f.getName() : ""); // one level of sub-folders
                continue;
            }
            String type = f.getType() != null ? f.getType() : "";
            String name = f.getName() != null ? f.getName() : "";
            boolean pdf = type.equals("application/pdf") || name.toLowerCase().endsWith(".pdf");
            if (!type.startsWith("image/") && !pdf) continue;
            JSObject o = new JSObject();
            o.put("id", f.getUri().toString());
            o.put("name", name);
            o.put("type", pdf ? "application/pdf" : type);
            o.put("size", f.length());
            o.put("modified", f.lastModified());
            o.put("folder", folder);
            out.put(o);
        }
    }

    @PluginMethod
    public void read(PluginCall call) {
        final String id = call.getString("id");
        if (id == null) {
            call.reject("no-id");
            return;
        }
        io.execute(() -> {
            try (InputStream in = getContext().getContentResolver().openInputStream(Uri.parse(id))) {
                if (in == null) {
                    call.reject("read-failed");
                    return;
                }
                ByteArrayOutputStream bytes = new ByteArrayOutputStream();
                byte[] buf = new byte[65536];
                long total = 0;
                int n;
                while ((n = in.read(buf)) != -1) {
                    total += n;
                    if (total > MAX_BYTES) {
                        call.reject("too-big");
                        return;
                    }
                    bytes.write(buf, 0, n);
                }
                JSObject ret = new JSObject();
                ret.put("data", Base64.encodeToString(bytes.toByteArray(), Base64.NO_WRAP));
                call.resolve(ret);
            } catch (SecurityException e) {
                call.reject("no-access");
            } catch (Exception e) {
                call.reject("read-failed: " + e.getMessage());
            }
        });
    }

    @PluginMethod
    public void forget(PluginCall call) {
        String u = call.getString("uri");
        try {
            if (u != null) {
                getContext().getContentResolver().releasePersistableUriPermission(Uri.parse(u), Intent.FLAG_GRANT_READ_URI_PERMISSION);
            }
        } catch (Exception ignored) {
        }
        call.resolve();
    }

    /** Opens one file from the watched folder in the phone's own viewer (PDF reader, Gallery, Drive). */
    @PluginMethod
    public void open(PluginCall call) {
        String id = call.getString("id");
        String type = call.getString("type", "*/*");
        if (id == null) {
            call.reject("no-id");
            return;
        }
        try {
            Intent i = new Intent(Intent.ACTION_VIEW);
            i.setDataAndType(Uri.parse(id), type);
            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            getActivity().startActivity(i);
            call.resolve();
        } catch (ActivityNotFoundException e) {
            call.reject("no-viewer");
        } catch (Exception e) {
            call.reject("open-failed: " + e.getMessage());
        }
    }

    private SharedPreferences prefs() {
        return getContext().getSharedPreferences("newbaby_keep", Context.MODE_PRIVATE);
    }

    /** Small settings mirror (Gemini key, folder links) that survives WebView storage being cleared. */
    @PluginMethod
    public void keep(PluginCall call) {
        String key = call.getString("key");
        String value = call.getString("value");
        if (key == null) {
            call.reject("no-key");
            return;
        }
        prefs().edit().putString(key, value == null ? "" : value).apply();
        call.resolve();
    }

    @PluginMethod
    public void recall(PluginCall call) {
        String key = call.getString("key");
        JSObject ret = new JSObject();
        ret.put("value", key == null ? "" : prefs().getString(key, ""));
        call.resolve(ret);
    }

    /** Opens a saved document (base64) in the phone's own viewer: no Google account involved. */
    @PluginMethod
    public void openData(PluginCall call) {
        final String data = call.getString("data");
        final String type = call.getString("type", "application/pdf");
        String name = call.getString("name", "document.pdf");
        if (data == null) {
            call.reject("no-data");
            return;
        }
        final String safe = name.replaceAll("[^A-Za-z0-9._ -]", "").trim().isEmpty() ? "document.pdf" : name.replaceAll("[^A-Za-z0-9._ -]", "").trim();
        io.execute(() -> {
            try {
                File dir = new File(getContext().getCacheDir(), "open");
                if (!dir.exists()) dir.mkdirs();
                File[] old = dir.listFiles();
                if (old != null) for (File o : old) if (System.currentTimeMillis() - o.lastModified() > 3600_000L) o.delete();
                File f = new File(dir, safe);
                try (FileOutputStream out = new FileOutputStream(f)) {
                    out.write(Base64.decode(data, Base64.DEFAULT));
                }
                Uri uri = FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", f);
                Intent i = new Intent(Intent.ACTION_VIEW);
                i.setDataAndType(uri, type);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
                getActivity().startActivity(i);
                call.resolve();
            } catch (ActivityNotFoundException e) {
                call.reject("no-viewer");
            } catch (Exception e) {
                call.reject("open-failed: " + e.getMessage());
            }
        });
    }

    /** Android's own account chooser for Google accounts; returns the picked email. Needs no permission. */
    @PluginMethod
    public void chooseAccount(PluginCall call) {
        Intent intent = AccountManager.newChooseAccountIntent(null, null, new String[] { "com.google" }, null, null, null, null);
        startActivityForResult(call, intent, "onAccountChosen");
    }

    @ActivityCallback
    private void onAccountChosen(PluginCall call, ActivityResult result) {
        if (call == null) return;
        Intent data = result.getData();
        if (result.getResultCode() != Activity.RESULT_OK || data == null) {
            call.reject("cancelled");
            return;
        }
        JSObject ret = new JSObject();
        ret.put("name", data.getStringExtra(AccountManager.KEY_ACCOUNT_NAME));
        call.resolve(ret);
    }
}
