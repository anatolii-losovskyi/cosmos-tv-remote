import android.content.Context;
import android.media.MediaMetadata;
import android.media.session.MediaController;
import android.media.session.MediaSessionManager;
import android.media.session.PlaybackState;
import android.os.Looper;

/**
 * Runs on the TV for a moment, with the rights of "adb shell":
 *   info PACKAGE       prints DURATION_MS, TITLE and ARTIST, separated by tabs
 *   seek PACKAGE MS    moves that app's player to a position
 */
public class TvMedia {
    public static void main(String[] args) {
        int code = 1;
        try {
            code = run(args);
        } catch (Throwable e) {
            System.out.println("Error: " + e);
        }
        System.out.flush();
        System.exit(code);
    }

    static String clean(String s) {
        return s == null ? "" : s.replaceAll("\\s+", " ").trim();
    }

    static int run(String[] args) throws Exception {
        Looper.prepareMainLooper();
        Class<?> threadClass = Class.forName("android.app.ActivityThread");
        Object thread = threadClass.getMethod("systemMain").invoke(null);
        Context context = (Context) threadClass.getMethod("getSystemContext").invoke(thread);
        MediaSessionManager manager = (MediaSessionManager) context.getSystemService(Context.MEDIA_SESSION_SERVICE);

        MediaController player = null;
        for (MediaController c : manager.getActiveSessions(null)) {
            if (!c.getPackageName().equals(args[1])) continue;
            PlaybackState state = c.getPlaybackState();
            boolean playing = state != null && state.getState() == PlaybackState.STATE_PLAYING;
            if (player == null || playing) player = c;
        }
        if (player == null) {
            System.out.println("Error: no player");
            return 1;
        }
        if (args[0].equals("seek")) {
            player.getTransportControls().seekTo(Long.parseLong(args[2]));
            System.out.println("ok");
            return 0;
        }
        MediaMetadata data = player.getMetadata();
        String title = data == null ? null : data.getString(MediaMetadata.METADATA_KEY_TITLE);
        if (title == null && data != null) title = data.getString(MediaMetadata.METADATA_KEY_DISPLAY_TITLE);
        long duration = data == null ? 0 : data.getLong(MediaMetadata.METADATA_KEY_DURATION);
        String artist = data == null ? null : data.getString(MediaMetadata.METADATA_KEY_ARTIST);
        System.out.println(duration + "\t" + clean(title) + "\t" + clean(artist));
        return 0;
    }
}
