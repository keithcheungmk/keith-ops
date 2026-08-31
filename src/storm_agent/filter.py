"""Source reliability filter inspired by Wikipedia perennial sources.

Official STORM matches perennial-source *names* against URL netloc, which
misses most real domains. This module maps those categories onto hostnames
and keeps Wikipedia/arXiv usable by default for research grounding.

See: https://en.wikipedia.org/wiki/Wikipedia:Reliable_sources/Perennial_sources
"""

from __future__ import annotations

from urllib.parse import urlparse

# Hosts corresponding to GENERALLY_UNRELIABLE / DEPRECATED / BLACKLISTED.
UNRELIABLE_HOSTS = frozenset(
    {
        "112.ua",
        "adfontesmedia.com",
        "alternet.org",
        "amazon.com",
        "ancestry.com",
        "answers.com",
        "antiwar.com",
        "bild.de",
        "theblaze.com",
        "blogspot.com",
        "blogger.com",
        "broadwayworld.com",
        "thecanary.co",
        "celebritynetworth.com",
        "coindesk.com",
        "counterpunch.org",
        "cracked.com",
        "dailyexpress.co.uk",
        "dailykos.com",
        "dailysabah.com",
        "dailywire.com",
        "discogs.com",
        "distractify.com",
        "facebook.com",
        "fb.com",
        "fandom.com",
        "thefederalist.com",
        "findagrave.com",
        "flickr.com",
        "gawker.com",
        "gbnews.com",
        "gbnews.uk",
        "goodreads.com",
        "imdb.com",
        "inquisitr.com",
        "ibtimes.com",
        "investopedia.com",
        "knowyourmeme.com",
        "linkedin.com",
        "livejournal.com",
        "medium.com",
        "metro.co.uk",
        "nypost.com",
        "theonion.com",
        "patheos.com",
        "thepostmillennial.com",
        "prnewswire.com",
        "quillette.com",
        "quora.com",
        "rawstory.com",
        "reddit.com",
        "redd.it",
        "redstate.com",
        "researchgate.net",
        "scribd.com",
        "sportskeeda.com",
        "stackexchange.com",
        "stackoverflow.com",
        "askubuntu.com",
        "tass.com",
        "tass.ru",
        "tvtropes.org",
        "twitter.com",
        "x.com",
        "t.co",
        "urbandictionary.com",
        "youtube.com",
        "youtu.be",
        "tiktok.com",
        "instagram.com",
        "pinterest.com",
        "tumblr.com",
        "wordpress.com",
        "wikileaks.org",
        "wikinews.org",
        "worldometers.info",
        "zdnet.com",
        "almayadeen.net",
        "baike.baidu.com",
        "cgtn.com",
        "crunchbase.com",
        "dailycaller.com",
        "dailymail.co.uk",
        "dailystar.co.uk",
        "theepochtimes.com",
        "frontpagemag.com",
        "thegatewaypundit.com",
        "globaltimes.cn",
        "thegrayzone.com",
        "hispantv.com",
        "jihadwatch.org",
        "last.fm",
        "lifesitenews.com",
        "mintpressnews.com",
        "nationalenquirer.com",
        "newsmax.com",
        "occupydemocrats.com",
        "oann.com",
        "presstv.ir",
        "projectveritas.com",
        "rt.com",
        "sputniknews.com",
        "thesun.co.uk",
        "telesurtv.net",
        "unz.com",
        "vdare.com",
        "wnd.com",
        "zerohedge.com",
        "breitbart.com",
        "examiner.com",
        "famousbirthdays.com",
        "infowars.com",
        "liveleak.com",
        "naturalnews.com",
        "opindia.com",
        "veteranstoday.com",
        "zoominfo.com",
        "chatgpt.com",
        "chat.openai.com",
    }
)

WIKIPEDIA_HOSTS = frozenset(
    {
        "wikipedia.org",
        "en.wikipedia.org",
        "www.wikipedia.org",
        "wikidata.org",
        "www.wikidata.org",
    }
)

PREPRINT_HOSTS = frozenset(
    {
        "arxiv.org",
        "export.arxiv.org",
        "biorxiv.org",
        "www.biorxiv.org",
        "medrxiv.org",
        "www.medrxiv.org",
        "ssrn.com",
        "papers.ssrn.com",
        "preprints.org",
        "www.preprints.org",
    }
)


def _hostname(url: str) -> str:
    try:
        host = urlparse(url).hostname or ""
    except Exception:
        return ""
    return host.lower().removeprefix("www.")


def is_valid_source(url: str, *, strict_wiki_sources: bool = False) -> bool:
    if not url or not url.startswith(("http://", "https://")):
        return False
    host = _hostname(url)
    if not host:
        return False
    if any(host == blocked or host.endswith(f".{blocked}") for blocked in UNRELIABLE_HOSTS):
        return False
    if strict_wiki_sources:
        if any(host == blocked or host.endswith(f".{blocked}") for blocked in WIKIPEDIA_HOSTS):
            return False
        if host in PREPRINT_HOSTS or any(host.endswith(f".{blocked}") for blocked in PREPRINT_HOSTS):
            return False
    return True


def filter_sources(sources, *, strict_wiki_sources: bool = False):
    return [
        source
        for source in sources
        if is_valid_source(source.url, strict_wiki_sources=strict_wiki_sources)
    ]
