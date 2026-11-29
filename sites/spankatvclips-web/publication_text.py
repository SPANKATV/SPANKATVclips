"""Standard SPANKATV promotion; preserves clip-specific editorial text."""
PROMOTION = """🔴 Acompanhe o SPANKATV:
Twitch: https://www.twitch.tv/spankatv
Kick: https://kick.com/spanka-tv
YouTube: https://www.youtube.com/@spankatv

💬 Entre no Discord: https://discord.gg/df3cQUZWE8
🇧🇷 Estamos montando um clã BR e recrutando jogadores para competir!"""

def description_with_promotion(text):
    text=str(text or '').strip()
    marker='🔴 Acompanhe o SPANKATV:'
    if marker in text:
        before, _, tail=text.partition(marker)
        # Remove only our exact block, preserving any text appended after it.
        block=marker+tail
        if block.startswith(PROMOTION):text=(before+block[len(PROMOTION):]).strip()
        else:return text[:5000]
    room=5000-len(PROMOTION)-2
    return (text[:room].rstrip()+'\n\n'+PROMOTION).strip()
