#!/usr/bin/env python3
# -*- coding: utf-8 -*-

__author__ = "ipetrash"


import json
import time

from dataclasses import dataclass, field, asdict
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag

session = requests.session()
session.headers["User-Agent"] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"
)


def get_html(url: str, *args, **kwargs) -> tuple[requests.Response, BeautifulSoup]:
    rs = session.get(url, *args, **kwargs)
    rs.raise_for_status()

    return rs, BeautifulSoup(rs.content, "html.parser")


@dataclass
class Episode:
    title: str
    url: str
    img_url: str
    description: str


@dataclass
class Season:
    title: str
    url: str
    cover_url: str
    episodes: list[Episode] = field(default_factory=list, repr=False)

    number_of_episodes: int = 0

    def __getattribute__(self, item):
        if item == "number_of_episodes":
            return len(self.episodes)
        return super().__getattribute__(item)


def _json_default(obj):
    if isinstance(obj, (Episode, Season)):
        return asdict(obj)

    return obj


def parse(sleep: float | int = 1) -> list[Season]:
    rs, soup = get_html("https://www.southpark4u.ru/seasons/")

    seasons: list[Season] = []

    for season_el in soup.select(".item.se.seasons"):
        poster_el: Tag | None = season_el.select_one(".poster")
        if not poster_el:
            raise Exception("Not found .poster")

        season_title: str = poster_el.a.img["alt"]
        season_url: str = urljoin(rs.url, poster_el.a["href"])
        cover_url: str = urljoin(rs.url, poster_el.a.img["src"])

        episodes: list[Episode] = []
        seasons.append(Season(season_title, season_url, cover_url, episodes))

        print(f"Loading season: {season_url}")
        rs_season, soup_season = get_html(season_url)

        for ep_el in soup_season.select(".episode-card"):
            ep_title: str = ep_el.select_one(".episode-image > img[alt]")["alt"]
            ep_url: str = urljoin(
                rs_season.url, ep_el.select_one("a.episode-link[href]")["href"]
            )
            ep_img_url: str = ep_el.select_one(".episode-image > img[src]")["src"]

            print(f"Loading episode: {ep_url}")
            _, soup_ep = get_html(season_url)
            ep_description: str = "\n".join(
                p.get_text(strip=True) for p in soup_ep.select(".wp-content > p")
            )

            episodes.append(
                Episode(
                    title=ep_title,
                    url=ep_url,
                    img_url=ep_img_url,
                    description=ep_description,
                )
            )

            time.sleep(sleep)

        time.sleep(sleep)

    return seasons


if __name__ == "__main__":
    seasons = parse()
    print("Total seasons:", len(seasons))
    print("Total episodes:", sum(s.number_of_episodes for s in seasons))

    json.dump(
        seasons,
        open("seasons.json", "w", encoding="utf-8"),
        ensure_ascii=False,
        indent=4,
        default=_json_default,
    )
