from storm_agent.filter import is_valid_source


def test_blocks_social_and_tabloid_hosts() -> None:
    assert not is_valid_source("https://www.reddit.com/r/machinelearning")
    assert not is_valid_source("https://twitter.com/someone/status/1")
    assert not is_valid_source("https://www.dailymail.co.uk/news/article.html")
    assert not is_valid_source("https://www.breitbart.com/tech/")
    assert not is_valid_source("https://medium.com/@user/post")


def test_allows_academic_and_project_hosts_by_default() -> None:
    assert is_valid_source("https://storm-project.stanford.edu/research/storm/")
    assert is_valid_source("https://arxiv.org/abs/2402.14207")
    assert is_valid_source("https://en.wikipedia.org/wiki/Large_language_model")
    assert is_valid_source("https://www.nature.com/articles/example")


def test_strict_mode_drops_wikipedia_and_preprints() -> None:
    wiki = "https://en.wikipedia.org/wiki/Large_language_model"
    preprint = "https://arxiv.org/abs/2402.14207"
    assert is_valid_source(wiki)
    assert not is_valid_source(wiki, strict_wiki_sources=True)
    assert not is_valid_source(preprint, strict_wiki_sources=True)


def test_rejects_non_http() -> None:
    assert not is_valid_source("ftp://example.com/file")
    assert not is_valid_source("")
