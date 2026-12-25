"""Theme data: names, CSS and accent colors.

Every theme draws a window with a title bar. Light colors by default, dark ones under
prefers-color-scheme. GitHub serves README images as <img>, so the SVG follows the viewer's theme on
its own. @AL@ and @AD@ stand for the accent (light, dark) and @P@ for the phosphor of the crt theme.
"""

ACCENTS = {  # (light, dark)
    "cyan": ("#0b7fa8", "#7dcfff"), "green": ("#3f7d1c", "#9ece6a"),
    "amber": ("#9a6700", "#e0af68"), "magenta": ("#7c3aed", "#bb9af7"),
    # Linux distributions: their signature color, and the host name shown in the title bar
    "ubuntu": ("#c7441a", "#f0743e"), "arch": ("#0f6ea8", "#1793d1"), "debian": ("#a80030", "#e8457a"),
    "fedora": ("#3c6eb4", "#79a8ef"), "mint": ("#4a8a1f", "#8fd14f"), "cachyos": ("#0b8c7a", "#33d6bf"),
    # System colors of the other themes
    "vscode": ("#007acc", "#3794ff"), "win": ("#005fb8", "#4cc2ff"), "mac": ("#007aff", "#0a84ff"),
    "ide": ("#3574f0", "#548af7"), "notebook": ("#d4561c", "#f0883e"),
    "browser": ("#1a73e8", "#8ab4f8"), "sql": ("#00758f", "#4fb3d9"), "git": ("#c7401b", "#f1643f"),
}
DISTRO_HOSTS = {"ubuntu": "ubuntu", "arch": "archlinux", "debian": "debian", "fedora": "fedora",
                "mint": "linuxmint", "cachyos": "cachyos"}
DEFAULT_ACCENT = {"terminal": "cyan", "editor": "vscode", "win11": "win", "macos": "mac", "ide": "ide",
                  "vim": "green", "notebook": "notebook", "crt": "amber", "browser": "browser", "sql": "sql",
                  "git": "git"}
# Phosphor colors of the crt theme; any other accent uses its dark value
CRT_PHOSPHOR = {"amber": "#ffb000", "green": "#41ff7a", "cyan": "#5ef1ff", "magenta": "#ff6ad5"}
# The handheld theme draws everything with four greens
HANDHELD = ("#0f380f", "#306230", "#8bac0f", "#9bbc0f")

# Terminal theme: windows with a title bar, monospace prompts, one accent color.
TERMINAL_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fbfbf8;stroke:#d6d3c9}.bar{fill:#efede6}
.tile{fill:#f4f2ec;stroke:#dcd8cc}
.chip{fill:#f1efe8;stroke:#d6d3c9}
.pill{fill:none;stroke:@AL@}
.track{fill:#e7e4dc}.trk{stroke:#e7e4dc}
.t1{fill:#24292f}.t2{fill:#6a6f78}.ac{fill:@AL@}
.c-blue{fill:#0b7fa8}.c-cyan{fill:#3f7d1c}.c-purple{fill:#7c3aed}.c-green{fill:#9a6700}
.sep{stroke:#dcd8cc}
.d-prod{fill:#3f7d1c}.d-proto{fill:#9a6700}
.k1{fill:#ff5f57}.k2{fill:#febc2e}.k3{fill:#28c840}
.h0{fill:#e7e4dc}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.35}.h2{fill-opacity:.6}.h3{fill-opacity:.82}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1117;stroke:#2a2f3a}.bar{fill:#161a22}
.tile{fill:#131722;stroke:#262c3a}
.chip{fill:#161b26;stroke:#2a3142}
.pill{stroke:@AD@}
.track{fill:#1d2230}.trk{stroke:#1d2230}
.t1{fill:#c0caf5}.t2{fill:#7a829e}.ac{fill:@AD@}
.c-blue{fill:#7dcfff}.c-cyan{fill:#9ece6a}.c-purple{fill:#bb9af7}.c-green{fill:#e0af68}
.sep{stroke:#262c3a}
.d-prod{fill:#9ece6a}.d-proto{fill:#e0af68}
.h0{fill:#1d2230}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Editor theme: code editor window with tabs, line numbers and syntax colors (Light+ / Dark+).
EDITOR_STYLE = """<style>
.f{font-family:"Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Cascadia Code","Fira Code",ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#e5e5e5}.bar{fill:#f3f3f3}.tab{fill:#ffffff}
.tile{fill:#f8f8f8;stroke:#e5e5e5}.chip{fill:#f3f3f3;stroke:#e5e5e5}.pill{fill:none;stroke:@AL@}
.track{fill:#e8e8e8}.trk{stroke:#e8e8e8}
.t1{fill:#1f1f1f}.t2{fill:#6e7681}.ac{fill:@AL@}
.kw{fill:#0000ff}.fn{fill:#795e26}.cm{fill:#008000}.str{fill:#a31515}.ty{fill:#267f99}.ln{fill:#a8a8a8}
.c-blue{fill:#0070c1}.c-cyan{fill:#267f99}.c-purple{fill:#af00db}.c-green{fill:#795e26}
.sep{stroke:#e5e5e5}.d-prod{fill:#388a34}.d-proto{fill:#bf8803}
.k1,.k2,.k3{fill:#c5c5c5}
.h0{fill:#ececec}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1e1e;stroke:#3c3c3c}.bar{fill:#252526}.tab{fill:#1e1e1e}
.tile{fill:#252526;stroke:#3c3c3c}.chip{fill:#2d2d2d;stroke:#3c3c3c}.pill{stroke:@AD@}
.track{fill:#333333}.trk{stroke:#333333}
.t1{fill:#d4d4d4}.t2{fill:#858585}.ac{fill:@AD@}
.kw{fill:#569cd6}.fn{fill:#dcdcaa}.cm{fill:#6a9955}.str{fill:#ce9178}.ty{fill:#4ec9b0}.ln{fill:#5a5a5a}
.c-blue{fill:#9cdcfe}.c-cyan{fill:#4ec9b0}.c-purple{fill:#c586c0}.c-green{fill:#dcdcaa}
.sep{stroke:#3c3c3c}.d-prod{fill:#89d185}.d-proto{fill:#cca700}
.k1,.k2,.k3{fill:#5a5a5a}
.h0{fill:#2d2d2d}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Classic theme: a 90s desktop window. Gray bevels look the same on light and dark pages.
CLASSIC_STYLE = """<style>
.f{font-family:Tahoma,"MS Sans Serif","Microsoft Sans Serif","Segoe UI",Geneva,Verdana,sans-serif}
.m{font-family:"Lucida Console","Courier New",Consolas,monospace}
.frame{fill:#c0c0c0;stroke:none}
.tile{fill:#ffffff;stroke:none}.chip{fill:#c0c0c0;stroke:none}.pill{fill:#c0c0c0;stroke:none}
.track{fill:#ffffff}.trk{stroke:#ffffff}
.t1{fill:#000000}.t2{fill:#404040}.ac{fill:#000080}
.c-blue{fill:#000080}.c-cyan{fill:#008080}.c-purple{fill:#800080}.c-green{fill:#008000}
.sep{stroke:#808080}.d-prod{fill:#008000}.d-proto{fill:#808000}
.hi{fill:#ffffff}.sh{fill:#808080}.dk{fill:#000000}.tbt{fill:#ffffff}
.tb1{stop-color:#000080}.tb2{stop-color:#1084d0}
.h0{fill:#ffffff}.h1{fill:#a6caf0}.h2{fill:#5f9bd6}.h3{fill:#1f5fbf}.h4{fill:#000080}
</style>"""

# Win11 theme: flat Mica windows, rounded corners, caption buttons, system accent.
WIN11_STYLE = """<style>
.f{font-family:"Segoe UI Variable Text","Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Cascadia Mono",Consolas,ui-monospace,SFMono-Regular,monospace}
.frame{fill:#f3f3f3;stroke:#d9d9d9}.bar{fill:#f3f3f3}
.tile{fill:#ffffff;stroke:#e5e5e5}.chip{fill:#ffffff;stroke:#e0e0e0}.pill{fill:#ffffff;stroke:#d0d0d0}
.track{fill:#d6d6d6}.trk{stroke:#d6d6d6}
.t1{fill:#1b1b1b}.t2{fill:#5f5f5f}.ac{fill:@AL@}
.c-blue{fill:#005fb8}.c-cyan{fill:#0f7b8a}.c-purple{fill:#8a3fd1}.c-green{fill:#0f7b0f}
.sep{stroke:#e5e5e5}.d-prod{fill:#0f7b0f}.d-proto{fill:#9d5d00}
.k1,.k2,.k3{fill:#5f5f5f}
.h0{fill:#e5e5e5}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#202020;stroke:#3a3a3a}.bar{fill:#202020}
.tile{fill:#2b2b2b;stroke:#3a3a3a}.chip{fill:#2d2d2d;stroke:#3d3d3d}.pill{fill:#2d2d2d;stroke:#4a4a4a}
.track{fill:#3d3d3d}.trk{stroke:#3d3d3d}
.t1{fill:#ffffff}.t2{fill:#a8a8a8}.ac{fill:@AD@}
.c-blue{fill:#4cc2ff}.c-cyan{fill:#6fd3e0}.c-purple{fill:#c7a1ff}.c-green{fill:#6ccb5f}
.sep{stroke:#333333}.d-prod{fill:#6ccb5f}.d-proto{fill:#fce100}
.k1,.k2,.k3{fill:#a8a8a8}
.h0{fill:#333333}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# macOS theme: light windows with traffic lights, unified title bar, system blue.
MACOS_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",Helvetica,Arial,sans-serif}
.m{font-family:"SF Mono",ui-monospace,Menlo,Monaco,Consolas,monospace}
.frame{fill:#ffffff;stroke:#d1d1d6}.bar{fill:#ececec}
.tile{fill:#f5f5f7;stroke:#e5e5ea}.chip{fill:#f2f2f7;stroke:#e5e5ea}.pill{fill:none;stroke:@AL@}
.track{fill:#e5e5ea}.trk{stroke:#e5e5ea}
.t1{fill:#1d1d1f}.t2{fill:#6e6e73}.ac{fill:@AL@}
.c-blue{fill:#007aff}.c-cyan{fill:#0071a4}.c-purple{fill:#af52de}.c-green{fill:#248a3d}
.sep{stroke:#e5e5ea}.d-prod{fill:#248a3d}.d-proto{fill:#c93400}
.k1{fill:#ff5f57}.k2{fill:#febc2e}.k3{fill:#28c840}
.h0{fill:#ebebf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1e1e;stroke:#3a3a3c}.bar{fill:#2c2c2e}
.tile{fill:#2c2c2e;stroke:#3a3a3c}.chip{fill:#2c2c2e;stroke:#3a3a3c}.pill{stroke:@AD@}
.track{fill:#3a3a3c}.trk{stroke:#3a3a3c}
.t1{fill:#f5f5f7}.t2{fill:#98989d}.ac{fill:@AD@}
.c-blue{fill:#0a84ff}.c-cyan{fill:#64d2ff}.c-purple{fill:#bf5af2}.c-green{fill:#30d158}
.sep{stroke:#3a3a3c}.d-prod{fill:#30d158}.d-proto{fill:#ff9f0a}
.h0{fill:#2c2c2e}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# IDE theme: a full IDE with a main toolbar, a tool window strip and its own syntax colors.
IDE_STYLE = """<style>
.f{font-family:Inter,"Segoe UI",-apple-system,BlinkMacSystemFont,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"JetBrains Mono","Fira Code",ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#dfe1e5}.bar{fill:#f7f8fa}.strip{fill:#f7f8fa}.icon{fill:none;stroke:#818594}
.tile{fill:#f7f8fa;stroke:#ebecf0}.chip{fill:#f2f3f5;stroke:#e1e3e8}.pill{fill:none;stroke:@AL@}
.track{fill:#ebecf0}.trk{stroke:#ebecf0}
.t1{fill:#1e1f22}.t2{fill:#6c707e}.ac{fill:@AL@}.mt{fill:#ffffff}
.kw{fill:#0033b3}.fn{fill:#00627a}.cm{fill:#8c8c8c;font-style:italic}.str{fill:#067d17}.ty{fill:#871094}.ln{fill:#aeb3c2}
.c-blue{fill:#0033b3}.c-cyan{fill:#00627a}.c-purple{fill:#871094}.c-green{fill:#067d17}
.sep{stroke:#ebecf0}.d-prod{fill:#208a3c}.d-proto{fill:#c27d04}
.k1{fill:#e55765}.k2{fill:#e2a53a}.k3{fill:#5fb865}
.h0{fill:#ebecf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#1e1f22;stroke:#393b40}.bar{fill:#2b2d30}.strip{fill:#2b2d30}.icon{stroke:#868a91}
.tile{fill:#2b2d30;stroke:#393b40}.chip{fill:#2b2d30;stroke:#43454a}.pill{stroke:@AD@}
.track{fill:#393b40}.trk{stroke:#393b40}
.t1{fill:#bcbec4}.t2{fill:#7a7e85}.ac{fill:@AD@}.mt{fill:#1e1f22}
.kw{fill:#cf8e6d}.fn{fill:#56a8f5}.cm{fill:#7a7e85}.str{fill:#6aab73}.ty{fill:#c77dbb}.ln{fill:#4b5059}
.c-blue{fill:#56a8f5}.c-cyan{fill:#2aacb8}.c-purple{fill:#c77dbb}.c-green{fill:#6aab73}
.sep{stroke:#393b40}.d-prod{fill:#5fb865}.d-proto{fill:#e2a53a}
.h0{fill:#2b2d30}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Vim theme: a modal editor, status line with the mode, relative line numbers, markdown buffer.
VIM_STYLE = """<style>
.f{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fafaf7;stroke:#d5d5cc}.bar{fill:#e9e9e2}
.tile{fill:#f2f2ec;stroke:#dcdcd2}.chip{fill:#f0f0e9;stroke:#d5d5cc}.pill{fill:none;stroke:@AL@}
.track{fill:#e4e4dc}.trk{stroke:#e4e4dc}
.t1{fill:#2b2b28}.t2{fill:#73736b}.ac{fill:@AL@}.mt{fill:#fafaf7}.ln{fill:#acaca2}
.c-blue{fill:#2f6fa8}.c-cyan{fill:#2c7f6e}.c-purple{fill:#8a4fae}.c-green{fill:#8a6a12}
.sep{stroke:#dcdcd2}.d-prod{fill:#4e8a1e}.d-proto{fill:#a86f00}
.k1{fill:#c8493f}.k2{fill:#c99a2e}.k3{fill:#5d9a3a}
.h0{fill:#e4e4dc}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.35}.h2{fill-opacity:.6}.h3{fill-opacity:.82}
@media (prefers-color-scheme:dark){
.frame{fill:#17171b;stroke:#2d2d34}.bar{fill:#25252c}
.tile{fill:#1d1d22;stroke:#2d2d34}.chip{fill:#202026;stroke:#33333b}.pill{stroke:@AD@}
.track{fill:#2a2a31}.trk{stroke:#2a2a31}
.t1{fill:#d8d8d0}.t2{fill:#8a8a82}.ac{fill:@AD@}.mt{fill:#17171b}.ln{fill:#4c4c55}
.c-blue{fill:#7fb4e6}.c-cyan{fill:#6fd0bb}.c-purple{fill:#c99ce6}.c-green{fill:#e3c16f}
.sep{stroke:#2d2d34}.d-prod{fill:#a3d977}.d-proto{fill:#e3b25a}
.h0{fill:#2a2a31}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Notebook theme: cells with execution counts, code input and output underneath.
NOTEBOOK_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:"Source Code Pro",ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#e0e0e0}.bar{fill:#f5f5f5}.cell{fill:#f5f5f5;stroke:#e0e0e0}.sel{fill:#1976d2}
.tile{fill:#ffffff;stroke:#e0e0e0}.chip{fill:#f5f5f5;stroke:#e0e0e0}.pill{fill:none;stroke:@AL@}
.track{fill:#eeeeee}.trk{stroke:#eeeeee}
.t1{fill:#212121}.t2{fill:#616161}.ac{fill:@AL@}.op{fill:#d84315}
.kw{fill:#008000}.fn{fill:#0055aa}.str{fill:#ba2121}.cm{fill:#408080}
.c-blue{fill:#1976d2}.c-cyan{fill:#00838f}.c-purple{fill:#7b1fa2}.c-green{fill:#388e3c}
.sep{stroke:#e0e0e0}.d-prod{fill:#388e3c}.d-proto{fill:#f57c00}
.k1{fill:#e53935}.k2{fill:#fbc02d}.k3{fill:#43a047}
.h0{fill:#eeeeee}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#111111;stroke:#424242}.bar{fill:#212121}.cell{fill:#212121;stroke:#424242}.sel{fill:#42a5f5}
.tile{fill:#1a1a1a;stroke:#424242}.chip{fill:#212121;stroke:#424242}.pill{stroke:@AD@}
.track{fill:#303030}.trk{stroke:#303030}
.t1{fill:#e0e0e0}.t2{fill:#9e9e9e}.ac{fill:@AD@}.op{fill:#ff8a65}
.kw{fill:#81c784}.fn{fill:#64b5f6}.str{fill:#ef9a9a}.cm{fill:#80cbc4}
.c-blue{fill:#64b5f6}.c-cyan{fill:#4dd0e1}.c-purple{fill:#ce93d8}.c-green{fill:#81c784}
.sep{stroke:#424242}.d-prod{fill:#81c784}.d-proto{fill:#ffb74d}
.h0{fill:#303030}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Handheld theme: a 90s handheld console screen. Four greens, the same on light and dark pages.
HANDHELD_STYLE = """<style>
.f,.m{font-family:"Press Start 2P",ui-monospace,"Lucida Console","Courier New",Consolas,monospace}
rect{shape-rendering:crispEdges}
.frame{fill:#9bbc0f;stroke:#0f380f}.bar{fill:#0f380f}
.tile{fill:none;stroke:#0f380f}.chip{fill:#8bac0f;stroke:#306230}.pill{fill:none;stroke:#0f380f}
.track{fill:#8bac0f}.trk{stroke:#8bac0f}
.t1{fill:#0f380f}.t2{fill:#306230}.ac{fill:#0f380f}.mt{fill:#9bbc0f}
.c-blue,.c-purple{fill:#0f380f}.c-cyan,.c-green{fill:#306230}
.sep{stroke:#306230}.d-prod{fill:#0f380f}.d-proto{fill:#8bac0f;stroke:#0f380f}
.k1,.k2,.k3{fill:#0f380f}
.h0{fill:#8bac0f;fill-opacity:.55}.h1{fill:#8bac0f}.h2{fill:#306230;fill-opacity:.65}.h3{fill:#306230}.h4{fill:#0f380f}
</style>"""

# CRT theme: a phosphor screen with scan lines and glow. Dark on light and dark pages alike.
CRT_STYLE = """<style>
.f,.m{font-family:"VT323","IBM Plex Mono",ui-monospace,"Lucida Console","Courier New",Consolas,monospace}
.frame{fill:#0b0a07;stroke:#2b2618}.bar{fill:#0b0a07}
.tile{fill:@P@;fill-opacity:.05;stroke:@P@;stroke-opacity:.35}.chip{fill:@P@;fill-opacity:.06;stroke:@P@;stroke-opacity:.45}
.pill{fill:none;stroke:@P@}
.track{fill:@P@;fill-opacity:.15}.trk{stroke:@P@;stroke-opacity:.15}
.t1{fill:@P@}.t2{fill:@P@;fill-opacity:.62}.ac{fill:@P@}.mt{fill:#0b0a07}
.c-blue,.c-cyan,.c-purple,.c-green{fill:@P@}
.sep{stroke:@P@;stroke-opacity:.3}.d-prod{fill:@P@}.d-proto{fill:@P@;fill-opacity:.45}
.k1,.k2,.k3{fill:@P@}
.h0{fill:@P@;fill-opacity:.08}.h1,.h2,.h3,.h4{fill:@P@}.h1{fill-opacity:.3}.h2{fill-opacity:.52}.h3{fill-opacity:.76}
</style>"""

# Browser theme: a browser window with an address bar; headings highlighted like the element inspector.
BROWSER_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace}
.frame{fill:#ffffff;stroke:#dadce0}.bar{fill:#f1f3f4}.field{fill:#ffffff;stroke:#dadce0}
.tile{fill:#f8f9fa;stroke:#e8eaed}.chip{fill:#f1f3f4;stroke:#dadce0}.pill{fill:none;stroke:@AL@}
.track{fill:#e8eaed}.trk{stroke:#e8eaed}
.t1{fill:#202124}.t2{fill:#5f6368}.ac{fill:@AL@}
.insp{fill:@AL@;fill-opacity:.08;stroke:@AL@}.tip{fill:#3c4043}.tipt{fill:#ffffff}.lk{fill:none;stroke:#5f6368}
.c-blue{fill:#1a73e8}.c-cyan{fill:#12858a}.c-purple{fill:#9334e6}.c-green{fill:#188038}
.sep{stroke:#e8eaed}.d-prod{fill:#188038}.d-proto{fill:#e37400}
.k1{fill:#ea4335}.k2{fill:#fbbc04}.k3{fill:#34a853}
.h0{fill:#ebedf0}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#202124;stroke:#3c4043}.bar{fill:#35363a}.field{fill:#202124;stroke:#5f6368}
.tile{fill:#292a2d;stroke:#3c4043}.chip{fill:#303134;stroke:#5f6368}.pill{stroke:@AD@}
.track{fill:#3c4043}.trk{stroke:#3c4043}
.t1{fill:#e8eaed}.t2{fill:#9aa0a6}.ac{fill:@AD@}
.insp{fill:@AD@;stroke:@AD@}.tip{fill:#e8eaed}.tipt{fill:#202124}.lk{stroke:#9aa0a6}
.c-blue{fill:#8ab4f8}.c-cyan{fill:#78d9ec}.c-purple{fill:#c58af9}.c-green{fill:#81c995}
.sep{stroke:#3c4043}.d-prod{fill:#81c995}.d-proto{fill:#fcad70}
.h0{fill:#303134}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# SQL theme: a database console. Headings are queries, cards are their results.
SQL_STYLE = """<style>
.f,.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fbfcfd;stroke:#d0d7de}.bar{fill:#eef1f4}
.tile{fill:#f6f8fa;stroke:#d0d7de}.chip{fill:#f6f8fa;stroke:#d0d7de}.pill{fill:none;stroke:@AL@}
.track{fill:#e5e8eb}.trk{stroke:#e5e8eb}.db{fill:none;stroke:@AL@}
.t1{fill:#1f2328}.t2{fill:#656d76}.ac{fill:@AL@}.kw{fill:#0550ae}.cm{fill:#6e7781}
.c-blue{fill:#0550ae}.c-cyan{fill:#1b7c83}.c-purple{fill:#8250df}.c-green{fill:#9a6700}
.sep{stroke:#d0d7de}.d-prod{fill:#1a7f37}.d-proto{fill:#9a6700}
.k1{fill:#cf222e}.k2{fill:#bf8700}.k3{fill:#1a7f37}
.h0{fill:#e5e8eb}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1419;stroke:#2b3440}.bar{fill:#161d25}
.tile{fill:#131a21;stroke:#2b3440}.chip{fill:#18202a;stroke:#2b3440}.pill{stroke:@AD@}
.track{fill:#1f2731}.trk{stroke:#1f2731}.db{stroke:@AD@}
.t1{fill:#d0d7de}.t2{fill:#8b949e}.ac{fill:@AD@}.kw{fill:#79c0ff}.cm{fill:#6e7681}
.c-blue{fill:#79c0ff}.c-cyan{fill:#56d4dd}.c-purple{fill:#d2a8ff}.c-green{fill:#e3b341}
.sep{stroke:#2b3440}.d-prod{fill:#56d364}.d-proto{fill:#e3b341}
.h0{fill:#1f2731}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# Git theme: commit graph lanes in the gutter, headings as commits with hash and refs.
GIT_STYLE = """<style>
.f{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.m{font-family:ui-monospace,SFMono-Regular,"SF Mono","JetBrains Mono",Consolas,"Liberation Mono",monospace}
.frame{fill:#fdfcfb;stroke:#d8d4cf}.bar{fill:#f2efeb}
.tile{fill:#f6f4f1;stroke:#e0dcd6}.chip{fill:#f3f0ec;stroke:#dcd7d0}.pill{fill:none;stroke:@AL@}
.track{fill:#e8e4de}.trk{stroke:#e8e4de}
.t1{fill:#24292f}.t2{fill:#6a6f78}.ac{fill:@AL@}
.hash{fill:#9a6700}.ref{fill:#b08800}.head{fill:#0b7fa8}.br{fill:#1a7f37}
.l1{fill:none;stroke:@AL@}.l2{fill:none;stroke:#8250df}.dot{fill:#fdfcfb}
.c-blue{fill:#0b7fa8}.c-cyan{fill:#1a7f37}.c-purple{fill:#8250df}.c-green{fill:#9a6700}
.sep{stroke:#e0dcd6}.d-prod{fill:#1a7f37}.d-proto{fill:#9a6700}
.k1{fill:#cf222e}.k2{fill:#bf8700}.k3{fill:#1a7f37}
.h0{fill:#e8e4de}.h1,.h2,.h3,.h4{fill:@AL@}.h1{fill-opacity:.3}.h2{fill-opacity:.55}.h3{fill-opacity:.8}
@media (prefers-color-scheme:dark){
.frame{fill:#0f1115;stroke:#2a2e36}.bar{fill:#171a20}
.tile{fill:#14171c;stroke:#262a31}.chip{fill:#181b21;stroke:#2a2e36}.pill{stroke:@AD@}
.track{fill:#1f232a}.trk{stroke:#1f232a}
.t1{fill:#d6dae0}.t2{fill:#868c96}.ac{fill:@AD@}
.hash{fill:#e3b341}.ref{fill:#d29922}.head{fill:#56d4dd}.br{fill:#56d364}
.l1{stroke:@AD@}.l2{stroke:#d2a8ff}.dot{fill:#0f1115}
.c-blue{fill:#56d4dd}.c-cyan{fill:#56d364}.c-purple{fill:#d2a8ff}.c-green{fill:#e3b341}
.sep{stroke:#262a31}.d-prod{fill:#56d364}.d-proto{fill:#e3b341}
.h0{fill:#1f232a}.h1,.h2,.h3,.h4{fill:@AD@}}
</style>"""

# "heatmap_palette": "colorblind". Levels 1 to 4 on light and on dark backgrounds. They differ in
# lightness, not only in hue (measurements in openspec/changes/archive/2026-12-24-add-accessibility-checks/design.md).
HEATMAP_COLORBLIND = (("#2b8fe7", "#016cc1", "#004a97", "#002472"),
                      ("#225fa6", "#3b85cb", "#4db1f0", "#8ee4ff"))

THEMES = ("terminal", "editor", "classic", "win11", "macos", "ide", "vim", "notebook", "handheld", "crt",
          "browser", "sql", "git")
STYLES = {"terminal": TERMINAL_STYLE, "editor": EDITOR_STYLE, "classic": CLASSIC_STYLE,
          "win11": WIN11_STYLE, "macos": MACOS_STYLE, "ide": IDE_STYLE, "vim": VIM_STYLE,
          "notebook": NOTEBOOK_STYLE, "handheld": HANDHELD_STYLE, "crt": CRT_STYLE, "browser": BROWSER_STYLE,
          "sql": SQL_STYLE, "git": GIT_STYLE}
