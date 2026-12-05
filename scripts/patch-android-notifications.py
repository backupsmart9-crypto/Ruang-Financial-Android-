#!/usr/bin/env python3
from pathlib import Path
import re
root=Path("android/app/src/main")
manifest=root/"AndroidManifest.xml"
s=manifest.read_text()
service='''\n        <service
            android:name=".GmailNotificationListener"
            android:label="Ruang Finansial - Notifikasi Gmail"
            android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"
            android:exported="true">
            <intent-filter>
                <action android:name="android.service.notification.NotificationListenerService" />
            </intent-filter>
        </service>\n'''
if "GmailNotificationListener" not in s:
    s=s.replace("</application>", service+"    </application>")
manifest.write_text(s)
java=root/"java/id/ruangfinansial/app"
java.mkdir(parents=True,exist_ok=True)
(java/"MainActivity.java").write_text("""package id.ruangfinansial.app;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;
public class MainActivity extends BridgeActivity {
 @Override public void onCreate(Bundle savedInstanceState) {
  registerPlugin(GmailNotificationPlugin.class);
  super.onCreate(savedInstanceState);
 }
}
""")
(java/"GmailNotificationPlugin.java").write_text("""package id.ruangfinansial.app;
import android.content.ComponentName;
import android.content.Intent;
import android.provider.Settings;
import com.getcapacitor.*;
import com.getcapacitor.annotation.CapacitorPlugin;
import org.json.JSONArray;
@CapacitorPlugin(name = "GmailNotification")
public class GmailNotificationPlugin extends Plugin {
 @PluginMethod public void getStatus(PluginCall call) {
  String enabled=Settings.Secure.getString(getContext().getContentResolver(),"enabled_notification_listeners");
  boolean granted=enabled!=null && enabled.contains(new ComponentName(getContext(),GmailNotificationListener.class).flattenToString());
  JSObject out=new JSObject(); out.put("granted",granted); call.resolve(out);
 }
 @PluginMethod public void openSettings(PluginCall call) {
  try { Intent i=new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS); i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); getContext().startActivity(i); call.resolve(); }
  catch(Exception e){ call.reject("Tidak dapat membuka pengaturan notifikasi",e); }
 }
 @PluginMethod public void getPending(PluginCall call) {
  String raw=getContext().getSharedPreferences("rf_gmail_notifications",0).getString("pending","[]");
  JSObject out=new JSObject();
  try { out.put("items",new JSArray(raw)); call.resolve(out); }
  catch(Exception e){ call.reject("Gagal membaca notifikasi tersimpan",e); }
 }
 @PluginMethod public void clearPending(PluginCall call) {
  getContext().getSharedPreferences("rf_gmail_notifications",0).edit().putString("pending","[]").apply();
  call.resolve();
 }
}
""")
(java/"GmailNotificationListener.java").write_text("""package id.ruangfinansial.app;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;
import android.app.Notification;
import android.os.Bundle;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
public class GmailNotificationListener extends NotificationListenerService {
 @Override public void onNotificationPosted(StatusBarNotification sbn) {
  if(sbn==null || !"com.google.android.gm".equals(sbn.getPackageName())) return;
  Notification n=sbn.getNotification(); if(n==null || n.extras==null) return;
  Bundle e=n.extras;
  CharSequence title=e.getCharSequence(Notification.EXTRA_TITLE);
  CharSequence text=e.getCharSequence(Notification.EXTRA_BIG_TEXT);
  if(text==null) text=e.getCharSequence(Notification.EXTRA_TEXT);
  CharSequence sub=e.getCharSequence(Notification.EXTRA_SUB_TEXT);
  String t=title==null?"":title.toString(), b=text==null?"":text.toString(), x=sub==null?"":sub.toString();
  String all=(t+" "+b+" "+x).toLowerCase(java.util.Locale.ROOT);
  if(!(all.contains("livin") || all.contains("bank mandiri") || all.contains("mandiri.co.id"))) return;
  try {
   SharedPreferences p=getSharedPreferences("rf_gmail_notifications",0);
   JSONArray a=new JSONArray(p.getString("pending","[]"));
   String key=sbn.getKey()==null?String.valueOf(sbn.getId()):sbn.getKey();
   boolean exists=false;
   for(int i=0;i<a.length();i++) if(key.equals(a.getJSONObject(i).optString("key"))) exists=true;
   if(exists) return;
   JSONObject item=new JSONObject(); item.put("key",key); item.put("title",t); item.put("text",b); item.put("subText",x); item.put("postedAt",sbn.getPostTime());
   a.put(item); while(a.length()>50) a.remove(0);
   p.edit().putString("pending",a.toString()).apply();
  } catch(Exception ignored) {}
 }
}
""")
