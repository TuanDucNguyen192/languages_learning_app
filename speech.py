"""Doc bang Web Speech API cua trinh duyet (component HTML tu dong phat)."""
import html
import json

import streamlit.components.v1 as components


def tts_html(text: str, lang: str = "en-US", rate: float = 0.92, autoplay: bool = True, height: int = 0) -> None:
    """Phat 1 doan text bang speechSynthesis. Giao dien trong suot."""
    safe = html.escape(text, quote=True)
    payload = json.dumps({"text": safe, "lang": lang, "rate": rate, "autoplay": autoplay})
    components.html(
        f"""
        <div id="tts-root" style="min-height:1px"></div>
        <script>
          (function() {{
            const data = {payload};
            const synth = window.speechSynthesis;
            if (!synth) return;

            function pickVoice(target) {{
              const all = synth.getVoices() || [];
              const base = target.split('-')[0];
              const matches = all.filter(v => {{
                const l = (v.lang || '').toLowerCase().replace('_','-');
                return l === target.toLowerCase() || l.startsWith(base + '-') || l === base;
              }});
              const score = (v) => {{
                const l = (v.lang || '').toLowerCase().replace('_','-');
                const n = (v.name || '').toLowerCase();
                let s = 0;
                if (l === target.toLowerCase()) s += 100;
                else if (l.startsWith(base + '-')) s += 50;
                if (/natural|neural/i.test(n)) s += 80;
                else if (/online/i.test(n)) s += 50;
                return s;
              }};
              matches.sort((a, b) => score(b) - score(a));
              return matches[0] || null;
            }}

            function speak() {{
              try {{
                synth.cancel();
                const u = new SpeechSynthesisUtterance(data.text);
                const v = pickVoice(data.lang);
                if (v) {{ u.voice = v; u.lang = v.lang; }} else {{ u.lang = data.lang; }}
                u.rate = data.rate;
                u.pitch = 1;
                u.volume = 1;
                synth.speak(u);
              }} catch (e) {{ /* ignore */ }}
            }}

            if (data.autoplay) {{
              // Doi voices load (Chrome async)
              if (synth.getVoices().length) speak();
              else {{
                let tries = 0;
                const iv = setInterval(() => {{
                  if (synth.getVoices().length || tries++ > 20) {{
                    clearInterval(iv);
                    speak();
                  }}
                }}, 120);
              }}
            }}
          }})();
        </script>
        """,
        height=height or 1,
    )
