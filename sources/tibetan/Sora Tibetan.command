#!/bin/sh
# Use the macOS font manager for this login only. Never copy into a Fonts folder.
set -eu
cd -P "$(dirname "$0")"
case "${1:-toggle}" in
    activate|deactivate|toggle|status) ;;
    *) echo "Usage: $0 [activate|deactivate|status]" >&2; exit 2 ;;
esac
exec /usr/bin/osascript -l JavaScript - "$PWD" "${1:-toggle}" <<'JXA'
ObjC.import("Foundation")
ObjC.import("CoreText")

function run(args) {
    const root = $.NSURL.fileURLWithPath(args[0])
    const files = ["Sora[wght].woff2", "Sora-Italic[wght].woff2"]
    const urls = files.map(name => root.URLByAppendingPathComponent(name))
    const session = Number($.kCTFontManagerScopeSession)
    const scopes = urls.map(url => $.CTFontManagerGetScopeForURL(url))
    let action = args[1]
    if (action === "status") {
        return scopes.map((scope, i) => files[i] + "  " +
            (scope === session ? "active for this login" : scope === 0 ? "inactive" : "managed elsewhere")
        ).join("\n")
    }
    if (action === "toggle") {
        action = scopes.every(scope => scope === session) ? "deactivate" : "activate"
    }
    const activate = action === "activate"
    const changed = []
    function apply(url, enable) {
        const err = Ref()
        const ok = enable
            ? $.CTFontManagerRegisterFontsForURL(url, session, err)
            : $.CTFontManagerUnregisterFontsForURL(url, session, err)
        if (!ok) {
            throw new Error("Could not " + (enable ? "activate " : "deactivate ") +
                ObjC.unwrap(url.lastPathComponent) + ". Check for another active copy of Sora.")
        }
    }
    try {
        urls.forEach(function(url, i) {
            if (scopes[i] !== 0 && scopes[i] !== session) {
                throw new Error(files[i] + " is already managed outside this session.")
            }
            if ((scopes[i] === session) === activate) return
            if (activate && !$.NSFileManager.defaultManager.fileExistsAtPath(url.path)) {
                throw new Error("Keep " + files[i] + " in the same folder as this command.")
            }
            apply(url, activate)
            changed.push(url)
        })
    } catch (error) {
        changed.reverse().forEach(url => apply(url, !activate))
        throw error
    }
    return activate
        ? "Sora is active for this login. Reopen your app and select Sora. Keep this folder in place. Run again to deactivate."
        : "Sora Tibetan has been deactivated for this login."
}
JXA
