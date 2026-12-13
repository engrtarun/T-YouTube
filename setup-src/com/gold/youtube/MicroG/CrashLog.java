package com.gold.youtube.MicroG;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Log;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/**
 * Crash and exit-reason recorder that works without adb.
 *
 * Why this exists: on a phone with no USB debugging, a patched YouTube that
 * closes on launch leaves nothing behind. Android keeps the last few
 * ApplicationExitInfo records (with stack traces) for the owning package, so
 * the app itself can read them and write a report into Downloads, which the
 * user (and a PC over SSH) can open.
 *
 * Everything here is best effort: no method throws, no report can stop a
 * launch.
 */
public final class CrashLog {
    private static final String TAG = "TytCrash";
    private static final String FOLDER = "T-YouTube";
    private static final int MAX_TRACE_CHARS = 20000;

    private static volatile Context appContext;
    private static volatile boolean handlerInstalled;

    private CrashLog() {
    }

    /** Installs a process-wide uncaught handler. Safe to call many times. */
    public static void install(Context context) {
        if (context == null) {
            return;
        }
        Context application = context.getApplicationContext();
        appContext = application != null ? application : context;
        if (handlerInstalled) {
            return;
        }
        synchronized (CrashLog.class) {
            if (handlerInstalled) {
                return;
            }
            handlerInstalled = true;
            final Thread.UncaughtExceptionHandler previous =
                    Thread.getDefaultUncaughtExceptionHandler();
            Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
                @Override
                public void uncaughtException(Thread thread, Throwable error) {
                    try {
                        save(appContext, "java", describe(thread, error));
                    } catch (Throwable ignored) {
                    }
                    if (previous != null) {
                        previous.uncaughtException(thread, error);
                    }
                }
            });
        }
    }

    /** Writes a full report (device + exit history) to Downloads, off-thread. */
    public static void writeStartupReport(final Context context) {
        final Context target = context == null ? appContext : context;
        if (target == null) {
            return;
        }
        Thread worker = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    save(target, "startup", buildReport(target));
                } catch (Throwable ignored) {
                }
            }
        }, "tyt-crash-report");
        worker.start();
    }

    public static String describe(Thread thread, Throwable error) {
        StringBuilder out = new StringBuilder();
        try {
            out.append("T YouTube crash\n");
            out.append("time: ").append(now()).append("\n");
            if (thread != null) {
                out.append("thread: ").append(thread.getName()).append("\n");
            }
            if (error != null) {
                StringWriter writer = new StringWriter();
                error.printStackTrace(new PrintWriter(writer));
                out.append(writer.toString());
            }
        } catch (Throwable ignored) {
        }
        return out.toString();
    }

    public static String buildReport(Context context) {
        StringBuilder out = new StringBuilder();
        out.append("T YouTube report\n");
        out.append("time: ").append(now()).append("\n");
        out.append(deviceInfo(context));
        out.append("\n--- exit history ---\n");
        out.append(exitInfo(context));
        return out.toString();
    }

    public static String deviceInfo(Context context) {
        StringBuilder out = new StringBuilder();
        try {
            PackageInfo info = context.getPackageManager()
                    .getPackageInfo(context.getPackageName(), 0);
            out.append("app: ").append(info.versionName)
                    .append(" (").append(info.versionCode).append(")\n");
        } catch (Throwable e) {
            out.append("app: unknown\n");
        }
        out.append("android: ").append(Build.VERSION.RELEASE)
                .append(" (SDK ").append(Build.VERSION.SDK_INT).append(")\n");
        out.append("device: ").append(Build.MANUFACTURER)
                .append(" ").append(Build.MODEL).append("\n");
        out.append("abis: ");
        for (int i = 0; i < Build.SUPPORTED_ABIS.length; i++) {
            if (i > 0) {
                out.append(", ");
            }
            out.append(Build.SUPPORTED_ABIS[i]);
        }
        out.append("\n");
        try {
            out.append("microG installed: ").append(MicroGInstaller.isInstalled(context))
                    .append("\n");
            out.append("microG enabled: ").append(MicroGInstaller.isEnabled(context))
                    .append("\n");
            out.append("microG version: ").append(MicroGInstaller.installedVersionName(context))
                    .append(" (").append(MicroGInstaller.installedVersionCode(context))
                    .append(")\n");
            out.append("microG ready: ").append(MicroGInstaller.isReady(context)).append("\n");
        } catch (Throwable e) {
            out.append("microG: unknown\n");
        }
        return out.toString();
    }

    public static String exitInfo(Context context) {
        StringBuilder out = new StringBuilder();
        if (Build.VERSION.SDK_INT < 30) {
            out.append("exit history needs Android 11+\n");
            return out.toString();
        }
        try {
            ActivityManager manager =
                    (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
            List<ApplicationExitInfo> records = manager.getHistoricalProcessExitReasons(
                    context.getPackageName(), 0, 6);
            if (records == null || records.isEmpty()) {
                out.append("no recorded exits\n");
                return out.toString();
            }
            for (int i = 0; i < records.size(); i++) {
                ApplicationExitInfo record = records.get(i);
                out.append("\n[").append(i + 1).append("] ");
                out.append("time=").append(timestamp(record.getTimestamp()));
                out.append(" reason=").append(reasonName(record.getReason()));
                out.append(" status=").append(record.getStatus());
                out.append(" process=").append(record.getProcessName());
                out.append(" importance=").append(record.getImportance());
                String description = record.getDescription();
                if (description != null && description.length() > 0) {
                    out.append(" description=").append(description);
                }
                out.append("\n");
                String trace = readTrace(record);
                if (trace != null && trace.length() > 0) {
                    out.append(trace).append("\n");
                }
            }
        } catch (Throwable e) {
            out.append("exit history unavailable: ").append(e).append("\n");
        }
        return out.toString();
    }

    /** Writes text to Downloads/T-YouTube and returns the path, or "". */
    static String save(Context context, String kind, String text) {
        if (context == null || text == null) {
            return "";
        }
        try {
            String stamp = new SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US)
                    .format(new Date());
            String name = "tyt-" + kind + "-" + stamp + ".txt";
            ContentValues values = new ContentValues();
            values.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
            values.put(MediaStore.MediaColumns.MIME_TYPE, "text/plain");
            if (Build.VERSION.SDK_INT >= 29) {
                values.put(MediaStore.MediaColumns.RELATIVE_PATH,
                        Environment.DIRECTORY_DOWNLOADS + "/" + FOLDER);
            }
            ContentResolver resolver = context.getContentResolver();
            Uri uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
            if (uri == null) {
                return "";
            }
            OutputStream stream = resolver.openOutputStream(uri);
            if (stream == null) {
                return "";
            }
            try {
                stream.write(text.getBytes("UTF-8"));
                stream.flush();
            } finally {
                stream.close();
            }
            Log.i(TAG, "saved " + name);
            return "/sdcard/Download/" + FOLDER + "/" + name;
        } catch (Throwable e) {
            Log.e(TAG, "report save failed", e);
            return "";
        }
    }

    private static String readTrace(ApplicationExitInfo record) {
        InputStream stream = null;
        BufferedReader reader = null;
        try {
            stream = record.getTraceInputStream();
            if (stream == null) {
                return "";
            }
            reader = new BufferedReader(new InputStreamReader(stream, "UTF-8"));
            StringBuilder out = new StringBuilder();
            String line;
            while ((line = reader.readLine()) != null) {
                out.append(line).append("\n");
                if (out.length() > MAX_TRACE_CHARS) {
                    out.append("... trace truncated ...\n");
                    break;
                }
            }
            return out.toString();
        } catch (Throwable e) {
            return "";
        } finally {
            try {
                if (reader != null) {
                    reader.close();
                }
            } catch (Throwable ignored) {
            }
            try {
                if (stream != null) {
                    stream.close();
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static String reasonName(int reason) {
        switch (reason) {
            case ApplicationExitInfo.REASON_CRASH:
                return "CRASH";
            case ApplicationExitInfo.REASON_CRASH_NATIVE:
                return "CRASH_NATIVE";
            case ApplicationExitInfo.REASON_ANR:
                return "ANR";
            case ApplicationExitInfo.REASON_INITIALIZATION_FAILURE:
                return "INIT_FAILURE";
            case ApplicationExitInfo.REASON_PERMISSION_CHANGE:
                return "PERMISSION_CHANGE";
            case ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE:
                return "EXCESSIVE_RESOURCE_USAGE";
            case ApplicationExitInfo.REASON_USER_REQUESTED:
                return "USER_REQUESTED";
            case ApplicationExitInfo.REASON_USER_STOPPED:
                return "USER_STOPPED";
            case ApplicationExitInfo.REASON_DEPENDENCY_DIED:
                return "DEPENDENCY_DIED";
            case ApplicationExitInfo.REASON_OTHER:
                return "OTHER";
            case ApplicationExitInfo.REASON_SIGNALED:
                return "SIGNALED";
            case ApplicationExitInfo.REASON_LOW_MEMORY:
                return "LOW_MEMORY";
            case ApplicationExitInfo.REASON_FREEZER:
                return "FREEZER";
            default:
                return "REASON_" + reason;
        }
    }

    private static String timestamp(long millis) {
        return new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US)
                .format(new Date(millis));
    }

    private static String now() {
        return new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US)
                .format(new Date());
    }
}
