package com.gold.youtube.MicroG;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;

/**
 * Declared only so the crash handler is installed before Application.onCreate.
 *
 * Android creates every provider before it calls Application.onCreate, so a
 * crash inside the patched YouTube application class is still recorded by
 * CrashLog and written to Downloads/T-YouTube.
 */
public final class CrashLogProvider extends ContentProvider {
    @Override
    public boolean onCreate() {
        try {
            CrashLog.install(getContext());
        } catch (Throwable ignored) {
        }
        return true;
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection,
                        String[] selectionArgs, String sortOrder) {
        return null;
    }

    @Override
    public String getType(Uri uri) {
        return null;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        return null;
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection,
                      String[] selectionArgs) {
        return 0;
    }
}
