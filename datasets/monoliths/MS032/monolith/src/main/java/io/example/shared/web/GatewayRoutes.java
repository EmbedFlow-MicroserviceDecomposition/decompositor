package io.example.shared.web;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * The gateway route table: which module serves a request path, and the path the original service saw after the
 * gateway's {@code RewritePath} filter ({@code /<prefix>/(?<remaining>.*)} to {@code /${remaining}}).
 */
public final class GatewayRoutes {

	private static final Pattern ROUTE = Pattern.compile("^/(user|friend|recommendation)(/.*)?$");
	private static final Pattern REWRITE = Pattern.compile("^/(?:user|friend|recommendation)/(?<remaining>.*)$");

	private GatewayRoutes() {
	}

	/**
	 * @return the module prefix ({@code user}, {@code friend}, {@code recommendation}) or {@code null} when no
	 * gateway route matches the path
	 */
	public static String route(String path) {
		Matcher matcher = ROUTE.matcher(path);
		return matcher.matches() ? matcher.group(1) : null;
	}

	public static String downstreamPath(String path) {
		Matcher matcher = REWRITE.matcher(path);
		return matcher.matches() ? "/" + matcher.group("remaining") : path;
	}
}
