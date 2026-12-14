package restdd.diagnose;

import restdd.spec.SpecNormaliser.NormalisedSpec;
import restdd.spec.SpecNormaliser.OperationSlice;

import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Operation of an executed request (D78 #2, #12; protocol 7's matching rule): strip the neutral base URL, drop query,
 * fragment and trailing slash, split into segments; candidates have the same method (exact), the same segment count,
 * equal literals, and {@code {p}} matching one non-empty segment; most literal segments wins, then literal over
 * parameter from left to right. No candidate → UNMATCHED; candidates identical up to parameter names → AMBIGUOUS.
 */
public final class RouteMatcher {

    public static final String NEUTRAL_BASE = "http://api.local";

    public enum Route { MATCHED, UNMATCHED, AMBIGUOUS }

    public record Match(Route route, OperationSlice operation, Map<String, String> pathParams, Map<String, String> query) {}

    private RouteMatcher() {}

    public static Match match(NormalisedSpec spec, String method, String url) {
        String rest = url == null ? "" : url;
        if (rest.startsWith(NEUTRAL_BASE)) {
            rest = rest.substring(NEUTRAL_BASE.length());
        } else {
            try {
                URI u = URI.create(rest);
                rest = (u.getRawPath() == null ? "" : u.getRawPath()) + (u.getRawQuery() == null ? "" : "?" + u.getRawQuery());
            } catch (IllegalArgumentException e) {
                return new Match(Route.UNMATCHED, null, Map.of(), Map.of());
            }
        }
        int hash = rest.indexOf('#');
        if (hash >= 0) {
            rest = rest.substring(0, hash);
        }
        String rawQuery = "";
        int q = rest.indexOf('?');
        if (q >= 0) {
            rawQuery = rest.substring(q + 1);
            rest = rest.substring(0, q);
        }
        Map<String, String> query = parseQuery(rawQuery);
        List<String> segs = segments(rest);

        OperationSlice best = null;
        boolean[] bestFlags = null;
        int bestLiterals = -1;
        boolean tie = false;
        for (OperationSlice op : spec.operations()) {
            if (!op.method().equalsIgnoreCase(method == null ? "" : method)) {
                continue;
            }
            List<String> tpl = segments(op.path());
            if (tpl.size() != segs.size()) {
                continue;
            }
            boolean[] flags = new boolean[tpl.size()];
            int literals = 0;
            boolean ok = true;
            for (int i = 0; i < tpl.size() && ok; i++) {
                String t = tpl.get(i);
                if (isParam(t)) {
                    ok = !segs.get(i).isEmpty();
                } else {
                    ok = t.equals(segs.get(i));
                    flags[i] = true;
                    literals++;
                }
            }
            if (!ok) {
                continue;
            }
            int cmp = best == null ? 1 : compare(literals, flags, bestLiterals, bestFlags);
            if (cmp > 0) {
                best = op;
                bestFlags = flags;
                bestLiterals = literals;
                tie = false;
            } else if (cmp == 0) {
                tie = true;
            }
        }
        if (best == null) {
            return new Match(Route.UNMATCHED, null, Map.of(), query);
        }
        if (tie) {
            return new Match(Route.AMBIGUOUS, null, Map.of(), query);
        }
        Map<String, String> params = new LinkedHashMap<>();
        List<String> tpl = segments(best.path());
        for (int i = 0; i < tpl.size(); i++) {
            if (isParam(tpl.get(i))) {
                params.put(tpl.get(i).substring(1, tpl.get(i).length() - 1), segs.get(i));
            }
        }
        return new Match(Route.MATCHED, best, Map.copyOf(params), query);
    }

    private static int compare(int lit, boolean[] f, int bestLit, boolean[] bf) {
        if (lit != bestLit) {
            return Integer.compare(lit, bestLit);
        }
        for (int i = 0; i < f.length; i++) {
            if (f[i] != bf[i]) {
                return f[i] ? 1 : -1;
            }
        }
        return 0;
    }

    private static boolean isParam(String s) {
        return s.length() > 2 && s.startsWith("{") && s.endsWith("}");
    }

    static List<String> segments(String path) {
        String p = path == null ? "" : path;
        while (p.length() > 1 && p.endsWith("/")) {
            p = p.substring(0, p.length() - 1);
        }
        List<String> out = new ArrayList<>();
        if (p.isEmpty() || p.equals("/")) {
            return out;
        }
        String[] parts = (p.startsWith("/") ? p.substring(1) : p).split("/", -1);
        for (String s : parts) {
            out.add(decodePath(s));
        }
        return out;
    }

    private static String decodePath(String s) {
        try {
            return URLDecoder.decode(s.replace("+", "%2B"), StandardCharsets.UTF_8);
        } catch (IllegalArgumentException e) {
            return s;
        }
    }

    private static Map<String, String> parseQuery(String raw) {
        Map<String, String> out = new LinkedHashMap<>();
        if (raw.isEmpty()) {
            return out;
        }
        for (String kv : raw.split("&")) {
            if (kv.isEmpty()) {
                continue;
            }
            int eq = kv.indexOf('=');
            String k = eq < 0 ? kv : kv.substring(0, eq);
            String v = eq < 0 ? "" : kv.substring(eq + 1);
            try {
                out.putIfAbsent(URLDecoder.decode(k, StandardCharsets.UTF_8), URLDecoder.decode(v, StandardCharsets.UTF_8));
            } catch (IllegalArgumentException e) {
                out.putIfAbsent(k, v);
            }
        }
        return out;
    }
}
