# WarpCord
A simple Tool for using Discord with Socks5/http proxy
> Because Discord doesn't need to know where you actually are.

```
██╗    ██╗ █████╗ ██████╗ ██████╗  ██████╗ ██████╗ ██████╗ ██╗██████╗ 
██║    ██║██╔══██╗██╔══██╗██╔══██╗██╔════╝██╔═══██╗██╔══██╗██║██╔══██╗
██║ █╗ ██║███████║██████╔╝██████╔╝██║     ██║   ██║██████╔╝██║██║  ██║
██║███╗██║██╔══██║██╔══██╗██╔═══╝ ██║     ██║   ██║██╔══██╗██║██║  ██║
╚███╔███╔╝██║  ██║██║  ██║██║     ╚██████╗╚██████╔╝██║  ██║██║██████╔╝
 ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝      ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝ 
```

A stupidly simple GTK4 launcher that wraps Discord in a proxy. That's it. No bloat, no BS.

## Why?
- Your network admin is annoying
- You want to route Discord through Tor
- You're paranoid (valid)
- You live in a country that thinks blocking Discord is a good idea
- You just like proxies idk

## What's New
**v1.0 - The "Actually Modern" Update:**
- Shiny new Adwaita UI that looks like it belongs in 2024
- **Multiple profiles** - Switch between home, work, Tor, and "definitely not your VPN" configs
- **Proxy authentication** - Username/password support for fancy proxies
- **Test your proxy** - Click a button before Discord yeeted itself into the void
- Modern preference rows, expandable sections, and toast notifications
- **Zero deprecated GTK warnings** - Uses latest Adwaita APIs (AlertDialog, ComboRow, EntryRow)
- Profile management with create/rename/delete operations

## Install
**Arch (btw):**
```bash
sudo pacman -S python gtk4 libadwaita python-gobject
chmod +x warpcord.py && ./warpcord.py
```

**Fedora:**
```bash
sudo dnf install python3 gtk4 libadwaita python3-gobject
chmod +x warpcord.py && ./warpcord.py
```

**Ubuntu/Debian:**
```bash
sudo apt install python3 gir1.2-gtk-4.0 gir1.2-adw-1 python3-gi
chmod +x warpcord.py && ./warpcord.py
```

**Other distros:** Figure it out, you got this.

## Use
1. Run it
2. Create/select a profile (or stick with Default like a normie)
3. Pick your proxy type
4. Enter IP and port
5. Add username/password if your proxy is bougie
6. Test it (optional but recommended unless you like pain)
7. Click the big blue "Launch Discord" button
8. Discord warps through space-time (via your proxy)

Settings auto-save to `~/.config/warpcord/config.json`

## Supported Proxies
- **SOCKS5** (the good one - supports TCP and UDP)
- **HTTP** (the okay one - just TCP)
- **None** (why are you even here?)

## Features
- Modern GTK4/Adwaita UI that doesn't look like it's from 2003
- Multiple profiles - home, coffee shop, Tor node, Mars relay
- Proxy authentication support
- Built-in proxy tester
- Actually remembers your settings
- Validates your input so you don't accidentally put "definitely.not.a.proxy" as your IP
- Clean Python code with type hints (because we're not savages)
- Toast notifications instead of annoying popup dialogs
- Expandable authentication section to keep UI clean
- Responsive layout with proper clamping
- Respects your system theme (dark mode gang rise up)
- Zero dependencies beyond the obvious GTK stuff

## How it works
Sets `http_proxy` and `https_proxy` env vars + passes `--proxy-server` to Discord. Boom. Magic.

Auth credentials get encoded into the proxy URL like `socks5://user:pass@127.0.0.1:9050` because that's how proxies roll.

## Config
Lives at `~/.config/warpcord/config.json`:
```json
{
  "profiles": [
    {
      "name": "Default",
      "proxy_type": "SOCKS5",
      "ip": "127.0.0.1",
      "port": "9050",
      "username": "",
      "password": ""
    },
    {
      "name": "Work VPN",
      "proxy_type": "HTTP",
      "ip": "10.0.0.1",
      "port": "8080",
      "username": "corporateslave",
      "password": "hunter2"
    }
  ],
  "current_profile": "Default"
}
```

Edit manually if you're into that kind of thing.

## Roadmap
Maybe I'll add:
- Auto-detect Discord installation path (for non-Arch peasants)
- Windows and Mac OS support (I need mental help)
- System tray icon with quick profile switching
- Import/export proxy configs
- Proxy chaining (because one proxy isn't paranoid enough)
- Built-in Tor integration (one-click onion routing)
- VPN kill switch integration
- Connection logs/statistics
- Custom Discord launch flags
- Flatpak/Snap packages (if I feel masochistic)
- Proxy speed testing and auto-selection
- GeoIP lookup to show where your proxy exits
- Support for other Electron apps (Slack, Teams, etc.)
- AI-powered proxy selection (we're not doing this)
- Making your crush like you back (outside project scope)

Maybe I won't. We'll see.

## Known Issues
- Assumes Discord lives at `/opt/discord/Discord` (change `DISCORD_PATH` if yours is special)
- Password stored in plaintext (it's your local config, encrypt your disk)
- Test button blocks UI briefly (async refactor maybe later?)
- Can't proxy Discord if Discord doesn't exist (working as intended)
- Won't bypass your existential dread (feature request: denied)

## FAQ

**Q: Does this work with Wayland?**  
A: Yes. GTK4 doesn't care about your display server drama.

**Q: Can I use this for other apps?**  
A: Sure, just change `DISCORD_PATH` to whatever. It's your computer.

**Q: Is my password safe?**  
A: It's stored in a JSON file in your home directory. Encrypt your disk or don't store passwords.

**Q: Why Python and not Rust/Go/C++?**  
A: Because I wanted to ship this before the heat death of the universe.

**Q: Does this hide my Discord activity from my ISP?**  
A: Only if your proxy does. This just routes traffic, it's not a VPN.

**Q: Can Discord detect I'm using a proxy?**  
A: They can see you're connecting from wherever your proxy exits. Use Tor if you're worried.

## Contributing
PRs welcome. Keep it simple, keep it clean. No blockchain, no AI, no NFTs.

Guidelines:
- Follow existing code style
- Type hints are mandatory
- Test your changes
- Update README if you add features
- Keep dependencies minimal

## License
GPL-3.0 - Free as in freedom

## Credits
Made with Python, GTK4, and spite towards geo-restrictions.

Special thanks to:
- The GNOME team for making GTK4/Adwaita actually good
- Whoever invented SOCKS5 (you're the real MVP)
- Discord for being blockable in the first place
- Coffee

---

**tl;dr:** Proxy launcher for Discord. Has profiles now. Works. Still won't fix your life.

*"It's not about privacy, it's about sending a message."* - Some guy, probably
