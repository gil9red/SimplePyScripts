#!/usr/bin/env python
# -*- coding: utf-8 -*-

__author__ = "ipetrash"


from dataclasses import dataclass, field, fields
from datetime import datetime
from textwrap import shorten
from typing import Any, Self, Literal

import requests
from requests.exceptions import RequestException

URL_BASE: str = "https://ru.yummy-ani.me"
URL_API_ANIME_SEARCH: str = f"{URL_BASE}/api/anime/"
URL_API_ANIME_FORMAT: str = f"{URL_BASE}/api/anime/{{name}}"
URL_ANIME_FORMAT: str = f"{URL_BASE}/catalog/item/{{name}}"

session = requests.session()
session.headers["User-Agent"] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:97.0) Gecko/20100101 Firefox/99.0"
)


def do_get(url: str, **kwargs) -> requests.Response:
    timeout: float | None = kwargs.get("timeout")
    if timeout is None:
        kwargs["timeout"] = 30.0

    exc: Exception | None = None
    for _ in range(5):
        try:
            rs: requests.Response = session.get(url, **kwargs)
            rs.raise_for_status()
            return rs
        except RequestException as e:  # NOTE: Были ошибки сети
            exc = e

    if exc is None:
        raise RuntimeError("Unexpected state: no response and no exception")
    raise exc


@dataclass
class Episodes:
    count: int
    aired: int
    next_date_secs: int
    next_date: datetime

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        next_date_secs: int = data["next_date"]

        return cls(
            count=data["count"],
            aired=data["aired"],
            next_date_secs=next_date_secs,
            next_date=datetime.fromtimestamp(next_date_secs),
        )


@dataclass
class Poster:
    fullsize: str
    big: str
    small: str
    medium: str
    huge: str
    mega: str

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class Rating:
    average: float
    counters: int
    kp_rating: float
    anidub_rating: float
    myanimelist_rating: float
    worldart_rating: float
    shikimori_rating: float

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class Genre:
    title: str
    url: str
    id: int
    alias: str

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class MinAge:
    value: int
    title_long: str
    title: str

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class AnimeStatus:
    value: int
    title: str
    alias: str
    class_name: str  # NOTE: 'class' — зарезервированное слово в Python

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(
            value=data["value"],
            title=data["title"],
            alias=data["alias"],
            class_name=data["class"],
        )


@dataclass
class AnimeType:
    name: str
    value: int
    shortname: str
    alias: str

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class RemoteIds:
    worldart_id: int
    shikimori_id: int
    anidub_id: int
    anilibria_alias: str
    myanimelist_id: int
    kp_id: int
    worldart_type: str
    sr_id: int

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class Top:
    category: int
    global_rank: int  # NOTE: 'global' — зарезервированное слово в Python

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(
            category=data["category"],
            global_rank=data["global"],
        )


@dataclass
class ViewingOrderData:
    text: str
    id: int
    index: int

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(**data)


@dataclass
class AnimeBase:
    title: str
    anime_url: str
    anime_id: int
    anime_status: AnimeStatus
    year: int
    description: str
    type: AnimeType
    poster: Poster

    @classmethod
    def _parse_base_kwargs(cls, data: dict[str, Any]) -> dict[str, Any]:
        return dict(
            title=data["title"],
            anime_url=data["anime_url"],
            anime_id=data["anime_id"],
            anime_status=AnimeStatus.parse(data["anime_status"]),
            year=data["year"],
            description=data["description"],
            type=AnimeType.parse(data["type"]),
            poster=Poster.parse(data["poster"]),
        )

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Self:
        return cls(
            **cls._parse_base_kwargs(data),
        )

    def get_anime_url_full(self) -> str:
        return URL_ANIME_FORMAT.format(name=self.anime_url)

    def __repr__(self) -> str:
        parts: list[str] = []

        for f in fields(self):
            if not f.repr:
                continue

            val = getattr(self, f.name)
            if f.name == "description" and isinstance(val, str):
                val = shorten(val, width=50, placeholder="...")

            parts.append(f"{f.name}={val!r}")

        return f"{self.__class__.__name__}({', '.join(parts)})"


@dataclass(repr=False)
class ViewingOrderItem(AnimeBase):
    data: ViewingOrderData
    user: dict[str, Any]
    rating: float | None = None

    @classmethod
    def _parse_base_kwargs(cls, data: dict[str, Any]) -> dict[str, Any]:
        return dict(
            **super()._parse_base_kwargs(data),
            data=ViewingOrderData.parse(data["data"]),
            user=data["user"],
            rating=data.get("rating"),
        )


@dataclass(kw_only=True, repr=False)
class AnimeShort(AnimeBase):
    genres: list[Genre]
    rating: Rating
    min_age: MinAge
    views: int
    season: int
    remote_ids: RemoteIds
    top: Top
    blocked_in: list[str] = field(default_factory=list)

    @classmethod
    def _parse_base_kwargs(cls, data: dict[str, Any]) -> dict[str, Any]:
        return dict(
            **super()._parse_base_kwargs(data),
            genres=[Genre.parse(g) for g in data.get("genres", [])],
            rating=Rating.parse(data["rating"]),
            min_age=MinAge.parse(data["min_age"]),
            views=data["views"],
            season=data["season"],
            remote_ids=RemoteIds.parse(data["remote_ids"]),
            top=Top.parse(data["top"]),
            blocked_in=data.get("blocked_in", []),
        )


@dataclass(kw_only=True, repr=False)
class Anime(AnimeShort):
    duration_secs: int
    episodes: Episodes = field(default_factory=Episodes)
    other_titles: list[str] = field(default_factory=list)
    viewing_order: list[ViewingOrderItem] = field(default_factory=list)

    @classmethod
    def _parse_base_kwargs(cls, data: dict[str, Any]) -> dict[str, Any]:
        data = data["response"]

        return dict(
            **super()._parse_base_kwargs(data),
            duration_secs=data["duration"],
            episodes=Episodes.parse(data["episodes"]),
            other_titles=data["other_titles"],
            viewing_order=[
                ViewingOrderItem.parse(obj) for obj in data["viewing_order"]
            ],
        )


def get_anime_by_url(url_or_name: str) -> Anime:
    # Учитываем, что url_or_name может быть ссылкой
    name: str = url_or_name.split("/")[-1]

    url: str = URL_API_ANIME_FORMAT.format(name=name)

    rs = do_get(url)
    return Anime.parse(rs.json())


# TODO: Нет поддержки фильтрации
def search_anime_videos_page(
    q: str = "",
    limit: int = 24,
    offset: int = 0,
    sort: Literal["top", "rating", "id", "title", "views", "rating_counters"] = "id",  # TODO: enum
    sort_forward: bool = False,
) -> list[AnimeShort]:
    rs = do_get(
        URL_API_ANIME_SEARCH,
        params=dict(
            q=q,
            limit=limit,
            offset=offset,
            sort=sort,
            sort_forward=sort_forward,
        ),
    )

    rs_data: list[dict[str, Any]] = rs.json().get("response")
    if rs_data is None:
        raise Exception('No found "response" in response')
    if not isinstance(rs_data, list):
        raise Exception(f'Not type list "response" in response:\n{rs_data!r}')

    return [AnimeShort.parse(d) for d in rs_data]


if __name__ == "__main__":
    anime_videos: list[AnimeShort] = search_anime_videos_page()
    assert len(anime_videos) > 0

    anime_videos: list[AnimeShort] = search_anime_videos_page(
        q="Необъятный океан",
        sort="title",
    )
    print(f"Video ({len(anime_videos)}):")
    for i, anime in enumerate(anime_videos, 1):
        print(f"    {i}. {anime}")
    """
    Video (6):
        1. AnimeShort(title='Необъятный океан 4', anime_url='neobyatnyy-okean-4', anime_id=30604, anime_status=AnimeStatus(value=2, title='анонс', alias='announcement', class_name='attention'), year=0, description='', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636978332.jpg', big='//imgproxy.yani.tv/posters/big/1636978332.webp', small='//imgproxy.yani.tv/posters/small/1636978332.webp', medium='//imgproxy.yani.tv/posters/medium/1636978332.webp', huge='//imgproxy.yani.tv/posters/huge/1636978332.avif', mega='//imgproxy.yani.tv/posters/mega/1636978332.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Романтика', url='/catalog/category/romantika', id=33, alias='romantika'), Genre(title='Повседневность', url='/catalog/category/povsednevnost', id=86, alias='povsednevnost')], rating=Rating(average=0, counters=0, kp_rating=0, anidub_rating=0, myanimelist_rating=0, worldart_rating=0, shikimori_rating=9.40740740740741), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=143191, season=0, remote_ids=RemoteIds(worldart_id=0, shikimori_id=65037, anidub_id=0, anilibria_alias='', myanimelist_id=65037, kp_id=0, worldart_type='animation', sr_id=0), top=Top(category=1058, global_rank=1844), blocked_in=['IN'])
        2. AnimeShort(title='Необъятный океан 3', anime_url='neobyatnyy-okean-3', anime_id=15, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2026, description='Иори Китахара поступил в университет в...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636966484.jpg', big='//imgproxy.yani.tv/posters/big/1636966484.webp', small='//imgproxy.yani.tv/posters/small/1636966484.webp', medium='//imgproxy.yani.tv/posters/medium/1636966484.webp', huge='//imgproxy.yani.tv/posters/huge/1636966484.avif', mega='//imgproxy.yani.tv/posters/mega/1636966484.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Романтика', url='/catalog/category/romantika', id=33, alias='romantika'), Genre(title='Повседневность', url='/catalog/category/povsednevnost', id=86, alias='povsednevnost')], rating=Rating(average=9.20850622406635, counters=3856, kp_rating=8.1, anidub_rating=0, myanimelist_rating=8.32, worldart_rating=8.1, shikimori_rating=8.46656782802076), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=4166879, season=3, remote_ids=RemoteIds(worldart_id=12629, shikimori_id=62542, anidub_id=0, anilibria_alias='grand-blue-season-3', myanimelist_id=62542, kp_id=1112986, worldart_type='animation', sr_id=0), top=Top(category=3, global_rank=8), blocked_in=['IN'])
        3. AnimeShort(title='Необъятный океан 2', anime_url='neobyatnyy-okean-2', anime_id=15109, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2025, description='Прошло три месяца с тех пор, как Иори Китахара...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636889109.jpg', big='//imgproxy.yani.tv/posters/big/1636889109.webp', small='//imgproxy.yani.tv/posters/small/1636889109.webp', medium='//imgproxy.yani.tv/posters/medium/1636889109.webp', huge='//imgproxy.yani.tv/posters/huge/1636889109.avif', mega='//imgproxy.yani.tv/posters/mega/1636889109.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Повседневность', url='/catalog/category/povsednevnost', id=86, alias='povsednevnost')], rating=Rating(average=9.11067012668934, counters=6551, kp_rating=8.1, anidub_rating=0, myanimelist_rating=8.49, worldart_rating=8, shikimori_rating=8.65315537979898), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=4020934, season=3, remote_ids=RemoteIds(worldart_id=12245, shikimori_id=59986, anidub_id=0, anilibria_alias='', myanimelist_id=59986, kp_id=1112986, worldart_type='animation', sr_id=0), top=Top(category=9, global_rank=14), blocked_in=['IN'])
        4. AnimeShort(title='Необъятный океан', anime_url='neob-yatnyj-okean', anime_id=2230, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2018, description='Иори Китахара поступил в университет в...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636690961.jpg', big='//imgproxy.yani.tv/posters/big/1636690961.webp', small='//imgproxy.yani.tv/posters/small/1636690961.webp', medium='//imgproxy.yani.tv/posters/medium/1636690961.webp', huge='//imgproxy.yani.tv/posters/huge/1636690961.avif', mega='//imgproxy.yani.tv/posters/mega/1636690961.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Повседневность', url='/catalog/category/povsednevnost', id=86, alias='povsednevnost')], rating=Rating(average=9.0750723766597, counters=10017, kp_rating=8.1, anidub_rating=0, myanimelist_rating=8.45, worldart_rating=8.2, shikimori_rating=8.64681019493646), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=2859363, season=3, remote_ids=RemoteIds(worldart_id=9590, shikimori_id=37105, anidub_id=0, anilibria_alias='grand-blue', myanimelist_id=37105, kp_id=1112986, worldart_type='animation', sr_id=545), top=Top(category=12, global_rank=18), blocked_in=['IN'])
        5. AnimeShort(title='Необъятные небеса 2', anime_url='neobyatnye-nebesa-tv-2', anime_id=975, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2013, description="Приключения пилотов IS'ов продолжаются! После...", type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636669144.jpg', big='//imgproxy.yani.tv/posters/big/1636669144.webp', small='//imgproxy.yani.tv/posters/small/1636669144.webp', medium='//imgproxy.yani.tv/posters/medium/1636669144.webp', huge='//imgproxy.yani.tv/posters/huge/1636669144.avif', mega='//imgproxy.yani.tv/posters/mega/1636669144.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Этти', url='/catalog/category/etti', id=11, alias='etti'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Меха', url='/catalog/category/meha', id=25, alias='meha'), Genre(title='Приключения', url='/catalog/category/priklyucheniya', id=32, alias='priklyucheniya'), Genre(title='Фантастика', url='/catalog/category/fantastika', id=37, alias='fantastika'), Genre(title='Экшен', url='/catalog/category/ekshen', id=63, alias='ekshen'), Genre(title='Гарем', url='/catalog/category/garem', id=77, alias='garem')], rating=Rating(average=6.95692883869661, counters=534, kp_rating=6.6, anidub_rating=0, myanimelist_rating=6.45, worldart_rating=6.6, shikimori_rating=6.85221367699023), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=94235, season=4, remote_ids=RemoteIds(worldart_id=1445, shikimori_id=18247, anidub_id=0, anilibria_alias='is-infinite-stratos-neobyatnye-nebesa-tv-2', myanimelist_id=18247, kp_id=600880, worldart_type='animation', sr_id=0), top=Top(category=3975, global_rank=10076), blocked_in=['IN'])
        6. AnimeShort(title='Необъятные небеса', anime_url='neobyatnye-nebesa', anime_id=973, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2011, description='В недалёком будущем японские учёные разработали...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1532687222.jpg', big='//imgproxy.yani.tv/posters/big/1532687222.webp', small='//imgproxy.yani.tv/posters/small/1532687222.webp', medium='//imgproxy.yani.tv/posters/medium/1532687222.webp', huge='//imgproxy.yani.tv/posters/huge/1532687222.avif', mega='//imgproxy.yani.tv/posters/mega/1532687222.avif'), genres=[Genre(title='Сэйнэн', url='/catalog/category/sejnen', id=10, alias='sejnen'), Genre(title='Этти', url='/catalog/category/etti', id=11, alias='etti'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Меха', url='/catalog/category/meha', id=25, alias='meha'), Genre(title='Силовые костюмы', url='/catalog/category/silovye-kostyumy', id=28, alias='silovye-kostyumy'), Genre(title='Приключения', url='/catalog/category/priklyucheniya', id=32, alias='priklyucheniya'), Genre(title='Фантастика', url='/catalog/category/fantastika', id=37, alias='fantastika'), Genre(title='Экшен', url='/catalog/category/ekshen', id=63, alias='ekshen'), Genre(title='Гарем', url='/catalog/category/garem', id=77, alias='garem'), Genre(title='Школьная жизнь', url='/catalog/category/shkola', id=95, alias='shkola'), Genre(title='Гендерная интрига', url='/catalog/category/trap', id=102, alias='trap')], rating=Rating(average=6.98179749650059, counters=879, kp_rating=6.6, anidub_rating=0, myanimelist_rating=6.6, worldart_rating=7.5, shikimori_rating=6.87979009030998), min_age=MinAge(value=5, title_long='R+ (есть сцены легкой эротики)', title='R+'), views=279877, season=1, remote_ids=RemoteIds(worldart_id=1899, shikimori_id=9041, anidub_id=0, anilibria_alias='is-infinite-stratos-neobyatnye-nebesa', myanimelist_id=9041, kp_id=600880, worldart_type='animation', sr_id=0), top=Top(category=4047, global_rank=10203), blocked_in=['IN'])
    """

    print("\n" + "-" * 50 + "\n")

    anime = get_anime_by_url(
        "https://site.yummyani.me/catalog/item/doktor-stoun-nauchnoe-buduschee-chast-2"
    )
    print(anime)
    """
    Anime(title='Доктор Стоун: Научное будущее. Часть 2', anime_url='doktor-stoun-nauchnoe-buduschee-chast-2', anime_id=19654, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2025, description='После стратегического маневра команда Сенку...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636857037.jpg', big='//imgproxy.yani.tv/posters/big/1636857037.webp', small='//imgproxy.yani.tv/posters/small/1636857037.webp', medium='//imgproxy.yani.tv/posters/medium/1636857037.webp', huge='//imgproxy.yani.tv/posters/huge/1636857037.avif', mega='//imgproxy.yani.tv/posters/mega/1636857037.avif'), genres=[Genre(title='Сёнэн', url='/catalog/category/senen', id=8, alias='senen'), Genre(title='Комедия', url='/catalog/category/komediya', id=16, alias='komediya'), Genre(title='Приключения', url='/catalog/category/priklyucheniya', id=32, alias='priklyucheniya'), Genre(title='Фантастика', url='/catalog/category/fantastika', id=37, alias='fantastika')], rating=Rating(average=9.03266538501352, counters=3643, kp_rating=8.2, anidub_rating=0, myanimelist_rating=8.5, worldart_rating=7.8, shikimori_rating=8.47911290322581), min_age=MinAge(value=3, title_long='PG-13 (от 13 лет)', title='PG-13'), views=1660189, season=3, remote_ids=RemoteIds(worldart_id=12436, shikimori_id=61322, anidub_id=0, anilibria_alias='dr-stone-science-future-part-2', myanimelist_id=61322, kp_id=1249511, worldart_type='animation', sr_id=0), top=Top(category=20, global_rank=29), blocked_in=['IN'], duration_secs=17569, episodes=Episodes(count=12, aired=12, next_date_secs=1752105600, next_date=datetime.datetime(2025, 7, 10, 5, 0)), other_titles=['Dr. Stone 4th Season Part 2', 'Dr. Stone: Science Future Part 2', 'Dr.STONE SCIENCE FUTURE 第2クール', 'Доктор Стоун: Наукове майбутнє. Частина 2'], viewing_order=[ViewingOrderItem(title='Доктор Стоун', anime_url='doktor-stoun', anime_id=247, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2019, description='Внезапное астрономическое явление странным...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1556252338.jpg', big='//imgproxy.yani.tv/posters/big/1556252338.webp', small='//imgproxy.yani.tv/posters/small/1556252338.webp', medium='//imgproxy.yani.tv/posters/medium/1556252338.webp', huge='//imgproxy.yani.tv/posters/huge/1556252338.avif', mega='//imgproxy.yani.tv/posters/mega/1556252338.avif'), data=ViewingOrderData(text='адаптация манги', id=3758, index=0), user={'list': {'list': None, 'is_fav': False}}, rating=8.71936707185767), ViewingOrderItem(title='Доктор Стоун: Каменные войны - Эпизод 0', anime_url='doktor-stoun-kamennye-vojny-epizod-0', anime_id=248, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2020, description='Краткий пересказ аниме-сериала «Доктор Стоун» с...', type=AnimeType(name='Спешл', value=5, shortname='спешл', alias='special'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636670610.jpg', big='//imgproxy.yani.tv/posters/big/1636670610.webp', small='//imgproxy.yani.tv/posters/small/1636670610.webp', medium='//imgproxy.yani.tv/posters/medium/1636670610.webp', huge='//imgproxy.yani.tv/posters/huge/1636670610.avif', mega='//imgproxy.yani.tv/posters/mega/1636670610.avif'), data=ViewingOrderData(text='компиляция сериала', id=3758, index=1), user={'list': {'list': None, 'is_fav': False}}, rating=8.18208373846934), ViewingOrderItem(title='Доктор Стоун: Каменные войны', anime_url='doktor-stoun-kamennye-vojny', anime_id=249, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2021, description='Тысячи лет прошли с тех пор, как всё...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636692354.jpg', big='//imgproxy.yani.tv/posters/big/1636692354.webp', small='//imgproxy.yani.tv/posters/small/1636692354.webp', medium='//imgproxy.yani.tv/posters/medium/1636692354.webp', huge='//imgproxy.yani.tv/posters/huge/1636692354.avif', mega='//imgproxy.yani.tv/posters/mega/1636692354.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=2), user={'list': {'list': None, 'is_fav': False}}, rating=8.5375734244242), ViewingOrderItem(title='Доктор Стоун: Рюсуй', anime_url='doktor-stoun-speshl', anime_id=5160, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2022, description='Оригинальный эпизод, который послужит связующим...', type=AnimeType(name='Спешл', value=5, shortname='спешл', alias='special'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636670611.jpg', big='//imgproxy.yani.tv/posters/big/1636670611.webp', small='//imgproxy.yani.tv/posters/small/1636670611.webp', medium='//imgproxy.yani.tv/posters/medium/1636670611.webp', huge='//imgproxy.yani.tv/posters/huge/1636670611.avif', mega='//imgproxy.yani.tv/posters/mega/1636670611.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=3), user={'list': {'list': None, 'is_fav': False}}, rating=8.54312522499342), ViewingOrderItem(title='Доктор Стоун: Новый мир', anime_url='doktor-stoun-noviy-mir', anime_id=10343, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2023, description='С амбициозным Рюсуи Нанами на борту Сенкуу...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636670612.jpg', big='//imgproxy.yani.tv/posters/big/1636670612.webp', small='//imgproxy.yani.tv/posters/small/1636670612.webp', medium='//imgproxy.yani.tv/posters/medium/1636670612.webp', huge='//imgproxy.yani.tv/posters/huge/1636670612.avif', mega='//imgproxy.yani.tv/posters/mega/1636670612.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=4), user={'list': {'list': None, 'is_fav': False}}, rating=8.57588723829851), ViewingOrderItem(title='Доктор Стоун: Новый мир | Часть 2', anime_url='doktor-stoun-noviy-mir-chast-2', anime_id=10557, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2023, description='Много лет назад астронавт Бьякуя оставил после...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636670613.jpg', big='//imgproxy.yani.tv/posters/big/1636670613.webp', small='//imgproxy.yani.tv/posters/small/1636670613.webp', medium='//imgproxy.yani.tv/posters/medium/1636670613.webp', huge='//imgproxy.yani.tv/posters/huge/1636670613.avif', mega='//imgproxy.yani.tv/posters/mega/1636670613.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=5), user={'list': {'list': None, 'is_fav': False}}, rating=8.62045864424302), ViewingOrderItem(title='Доктор Стоун: Научное будущее', anime_url='doktor-stoun-4', anime_id=11552, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2025, description='Разрешив кризис в Королевстве Окаменения, Сенку...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636781582.jpg', big='//imgproxy.yani.tv/posters/big/1636781582.webp', small='//imgproxy.yani.tv/posters/small/1636781582.webp', medium='//imgproxy.yani.tv/posters/medium/1636781582.webp', huge='//imgproxy.yani.tv/posters/huge/1636781582.avif', mega='//imgproxy.yani.tv/posters/mega/1636781582.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=6), user={'list': {'list': None, 'is_fav': False}}, rating=8.81156258521955), ViewingOrderItem(title='Доктор Стоун: Научное будущее. Часть 2', anime_url='doktor-stoun-nauchnoe-buduschee-chast-2', anime_id=19654, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2025, description='После стратегического маневра команда Сенку...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636857037.jpg', big='//imgproxy.yani.tv/posters/big/1636857037.webp', small='//imgproxy.yani.tv/posters/small/1636857037.webp', medium='//imgproxy.yani.tv/posters/medium/1636857037.webp', huge='//imgproxy.yani.tv/posters/huge/1636857037.avif', mega='//imgproxy.yani.tv/posters/mega/1636857037.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=7), user={'list': {'list': None, 'is_fav': False}}, rating=9.03266538501352), ViewingOrderItem(title='Доктор Стоун: Научное будущее | Часть 3', anime_url='doktor-stoun-nauchnoe-buduschee-chast-3', anime_id=23710, anime_status=AnimeStatus(value=0, title='вышел', alias='released', class_name=''), year=2026, description='Заключительная глава величайшего научного...', type=AnimeType(name='Сериал', value=1, shortname='ТВ', alias='tv'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636923911.jpg', big='//imgproxy.yani.tv/posters/big/1636923911.webp', small='//imgproxy.yani.tv/posters/small/1636923911.webp', medium='//imgproxy.yani.tv/posters/medium/1636923911.webp', huge='//imgproxy.yani.tv/posters/huge/1636923911.avif', mega='//imgproxy.yani.tv/posters/mega/1636923911.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=8), user={'list': {'list': None, 'is_fav': False}}, rating=8.91317926286084), ViewingOrderItem(title='Доктор Стоун: Терраформирование', anime_url='doktor-stoun-terraformirovanie', anime_id=30861, anime_status=AnimeStatus(value=2, title='анонс', alias='announcement', class_name='attention'), year=0, description='Продолжение «Доктор Стоун: Научное будущее....', type=AnimeType(name='Неизвестно', value=0, shortname='Неизвестно', alias='unknown'), poster=Poster(fullsize='//imgproxy.yani.tv/posters/full/1636987410.jpg', big='//imgproxy.yani.tv/posters/big/1636987410.webp', small='//imgproxy.yani.tv/posters/small/1636987410.webp', medium='//imgproxy.yani.tv/posters/medium/1636987410.webp', huge='//imgproxy.yani.tv/posters/huge/1636987410.avif', mega='//imgproxy.yani.tv/posters/mega/1636987410.avif'), data=ViewingOrderData(text='продолжение', id=3758, index=9), user={'list': {'list': None, 'is_fav': False}}, rating=None)])
    """

    import json
    from dataclasses import asdict
    from datetime import date, datetime

    print(
        json.dumps(
            asdict(anime),
            indent=4,
            ensure_ascii=False,
            default=(
                lambda obj: (
                    obj.isoformat() if isinstance(obj, (datetime, date)) else obj
                )
            ),
        )
    )
    """
    {
        "title": "Доктор Стоун: Научное будущее. Часть 2",
        "anime_url": "doktor-stoun-nauchnoe-buduschee-chast-2",
        "anime_id": 19654,
        "anime_status": {
            "value": 0,
            "title": "вышел",
            "alias": "released",
            "class_name": ""
        },
        "year": 2025,
        "description": "После стратегического маневра команда Сенку Исигами задерживает более развитые в научном отношении силы доктора Ксено. Перемирие между двумя фракциями позволяет основать Город Кукурузы в Северной Америке, вселяя надежду на процветание населения в будущем. Тем временем Сенку и несколько его товарищей спешат к Амазонии в Южной Америке — эпицентру воздействия луча окаменения — чтобы создать Город Сверхсплавов и продвинуть свой проект космического корабля.\n\nОпасные враги продолжают преследовать Сенку и его спутников, и это гонка со временем, чтобы добраться до сердца густой Амазонии. По мере того, как неожиданные союзники и научные разработки подпитывают этот этап их путешествия, Сенку как никогда близок к тому, чтобы наконец разгадать тайну феномена окаменения.",
        "type": {
            "name": "Сериал",
            "value": 1,
            "shortname": "ТВ",
            "alias": "tv"
        },
        "poster": {
            "fullsize": "//imgproxy.yani.tv/posters/full/1636857037.jpg",
            "big": "//imgproxy.yani.tv/posters/big/1636857037.webp",
            "small": "//imgproxy.yani.tv/posters/small/1636857037.webp",
            "medium": "//imgproxy.yani.tv/posters/medium/1636857037.webp",
            "huge": "//imgproxy.yani.tv/posters/huge/1636857037.avif",
            "mega": "//imgproxy.yani.tv/posters/mega/1636857037.avif"
        },
        "genres": [
            {
                "title": "Сёнэн",
                "url": "/catalog/category/senen",
                "id": 8,
                "alias": "senen"
            },
            {
                "title": "Комедия",
                "url": "/catalog/category/komediya",
                "id": 16,
                "alias": "komediya"
            },
            {
                "title": "Приключения",
                "url": "/catalog/category/priklyucheniya",
                "id": 32,
                "alias": "priklyucheniya"
            },
            {
                "title": "Фантастика",
                "url": "/catalog/category/fantastika",
                "id": 37,
                "alias": "fantastika"
            }
        ],
        "rating": {
            "average": 9.03266538501352,
            "counters": 3643,
            "kp_rating": 8.2,
            "anidub_rating": 0,
            "myanimelist_rating": 8.5,
            "worldart_rating": 7.8,
            "shikimori_rating": 8.47911290322581
        },
        "min_age": {
            "value": 3,
            "title_long": "PG-13 (от 13 лет)",
            "title": "PG-13"
        },
        "views": 1660189,
        "season": 3,
        "remote_ids": {
            "worldart_id": 12436,
            "shikimori_id": 61322,
            "anidub_id": 0,
            "anilibria_alias": "dr-stone-science-future-part-2",
            "myanimelist_id": 61322,
            "kp_id": 1249511,
            "worldart_type": "animation",
            "sr_id": 0
        },
        "top": {
            "category": 20,
            "global_rank": 29
        },
        "blocked_in": [
            "IN"
        ],
        "duration_secs": 17569,
        "episodes": {
            "count": 12,
            "aired": 12,
            "next_date_secs": 1752105600,
            "next_date": "2025-07-10T05:00:00"
        },
        "other_titles": [
            "Dr. Stone 4th Season Part 2",
            "Dr. Stone: Science Future Part 2",
            "Dr.STONE SCIENCE FUTURE 第2クール",
            "Доктор Стоун: Наукове майбутнє. Частина 2"
        ],
        "viewing_order": [
            {
                "title": "Доктор Стоун",
                "anime_url": "doktor-stoun",
                "anime_id": 247,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2019,
                "description": "Внезапное астрономическое явление странным образом подействовало на живых существ всей планеты. Животные, птицы, люди стали камнем. Во сне, на бегу, во время крика… Многие погибли, но большинство оказалось запертыми внутри своих бездвижных тел на сотни, тысячи лет. Каменный плен жесток, но также внезапно, как возник, он прошел для Тайдзю Оки. Этот парень — обычный старшеклассник и случившееся застало его в тот момент, когда он решился признаться девушке. Чувство к ней помогло ему сохранить разум, но отыскав возлюбленную, он обнаруживает, что та — все еще статуя. Впадать в отчаяние рано, Тайдзю встречает своего школьного друга Сэнку. Вместе им предстоит выжить на Земле в эпоху нового каменного века. \n",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1556252338.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1556252338.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1556252338.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1556252338.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1556252338.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1556252338.avif"
                },
                "data": {
                    "text": "адаптация манги",
                    "id": 3758,
                    "index": 0
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.71936707185767
            },
            {
                "title": "Доктор Стоун: Каменные войны - Эпизод 0",
                "anime_url": "doktor-stoun-kamennye-vojny-epizod-0",
                "anime_id": 248,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2020,
                "description": "Краткий пересказ аниме-сериала «Доктор Стоун» с дополнительными сценами, который был показан на официальном YouTube-канале «Jump».",
                "type": {
                    "name": "Спешл",
                    "value": 5,
                    "shortname": "спешл",
                    "alias": "special"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636670610.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636670610.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636670610.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636670610.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636670610.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636670610.avif"
                },
                "data": {
                    "text": "компиляция сериала",
                    "id": 3758,
                    "index": 1
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.18208373846934
            },
            {
                "title": "Доктор Стоун: Каменные войны",
                "anime_url": "doktor-stoun-kamennye-vojny",
                "anime_id": 249,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2021,
                "description": "Тысячи лет прошли с тех пор, как всё человечество мгновенно окаменело от загадочного явления. Проснувшись и не узнав сильно изменившийся свет, Сэнку Исигами — гений, обладающий сверхчеловеческим интеллектом — застал лишь жалкие окаменевшие останки, свидетельствующие о том, что некогда здесь существовала развитая цивилизация. Застигнутый врасплох, но не отчаявшийся, Сэнку решает вернуть прежний мир силой науки. Со временем к нему присоединяются новые друзья и вместе создают Научное королевство. Огонь, утюг, электричество, стекло, мобильный телефон... На развитие от каменного века до современной цивилизации человечеству потребовалось более двух миллионов лет, Исигами с друзьями же прошли эти этапы гораздо быстрее благодаря уже имеющимся знаниям, навыкам и усердию. Однако не всё так гладко, как хотелось бы. Бывший сильнейшим учеником старшей школы, Цукаса Сисио возглавляет Империю силы, противостоящую Научному королевству. Цель Цукасы — очистить человечество, и он сделает всё возможное, чтобы остановить развитие науки с помощью могущественной военной силы. Что же противопоставит своему сопернику вундеркинд Сэнку?\n\nКаменная война началась!",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636692354.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636692354.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636692354.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636692354.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636692354.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636692354.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 2
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.5375734244242
            },
            {
                "title": "Доктор Стоун: Рюсуй",
                "anime_url": "doktor-stoun-speshl",
                "anime_id": 5160,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2022,
                "description": "Оригинальный эпизод, который послужит связующим звеном между событиями второго и третьего сезонов аниме «Доктор Стоун».",
                "type": {
                    "name": "Спешл",
                    "value": 5,
                    "shortname": "спешл",
                    "alias": "special"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636670611.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636670611.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636670611.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636670611.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636670611.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636670611.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 3
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.54312522499342
            },
            {
                "title": "Доктор Стоун: Новый мир",
                "anime_url": "doktor-stoun-noviy-mir",
                "anime_id": 10343,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2023,
                "description": "С амбициозным Рюсуи Нанами на борту Сенкуу Исигами и его команда почти готовы пересечь моря и достичь другого конца света, где зародился причудливый зеленый свет, окаменевший человечество.  Благодаря возрождению искусного повара, для всего экипажа готовится достаточно еды, а невероятное изобретение GPS обещает обеспечить безопасность в открытом море.\n\n Подготовка к предстоящему путешествию идет гладко, пока Сенку не получает жуткое сообщение из загадочного источника.  Более целеустремленный, чем когда-либо, ученый намеревается исследовать новый мир и узнать, что он может предложить для его научного дела.  Хотя неизведанные территории могут таить в себе неприятные сюрпризы, Сенкуу, с небольшой помощью науки, готов принять любой вызов.",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636670612.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636670612.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636670612.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636670612.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636670612.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636670612.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 4
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.57588723829851
            },
            {
                "title": "Доктор Стоун: Новый мир | Часть 2",
                "anime_url": "doktor-stoun-noviy-mir-chast-2",
                "anime_id": 10557,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2023,
                "description": "Много лет назад астронавт Бьякуя оставил после себя драгоценные материалы в надежде, что его сын, научно одаренный Сенку, однажды их найдет.  В настоящее время Кохаку и Гинро из Королевства Науки проникли в гарем лидера Королевства Окаменения с помощью местной девушки Амариллис.  Поначалу их миссия продвигается без сучка и задоринки.  К сожалению, ошибка, допущенная Кохаку и Гинро, заставляет министра Ибару и сильнейшего воина острова Моза идентифицировать вторгшийся дуэт как врагов.\n\n Хуже того, Моз преследует Амариллис, когда она возвращается, чтобы сообщить Сенкуу новости, и обнаруживает секретное убежище ученого.  Однако планы Моза не совпадают с планами Ибары — он хочет свергнуть министра и оставить устройство окаменения себе.  Если Сенку правильно разыграет свои карты, он сможет обрести могущественного союзника и выиграть войну раз и навсегда.",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636670613.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636670613.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636670613.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636670613.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636670613.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636670613.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 5
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.62045864424302
            },
            {
                "title": "Доктор Стоун: Научное будущее",
                "anime_url": "doktor-stoun-4",
                "anime_id": 11552,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2025,
                "description": "Разрешив кризис в Королевстве Окаменения, Сенку и его спутники готовятся напрямую разобраться с вдохновителем феномена окаменения, который, предположительно, обитает на Луне. Однако амбициозный проект космического корабля требует огромных человеческих ресурсов и критически важных ресурсов, разбросанных по всему миру. Таким образом, исследовательская группа Королевства Науки начинает свое трансконтинентальное путешествие на корабле «Персей», чтобы собрать их всех.\n\nОснащенная современными технологиями и усиленная новыми, способными членами своих рядов, исследовательская группа уверена в своих силах, отправляясь к своей первой цели: Америке. Вскоре они понимают, что в регионе теперь действуют противники, контролирующие необходимые им ресурсы, используя научные технологии, которые не уступают, а то и превосходят их собственные. В битве науки против науки Сенку и его команда должны перехитрить своих соперников, если они хотят иметь хоть какой-то шанс обеспечить дальнейшее выживание и возрождение человечества.",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636781582.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636781582.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636781582.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636781582.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636781582.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636781582.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 6
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.81156258521955
            },
            {
                "title": "Доктор Стоун: Научное будущее. Часть 2",
                "anime_url": "doktor-stoun-nauchnoe-buduschee-chast-2",
                "anime_id": 19654,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2025,
                "description": "После стратегического маневра команда Сенку Исигами задерживает более развитые в научном отношении силы доктора Ксено. Перемирие между двумя фракциями позволяет основать Город Кукурузы в Северной Америке, вселяя надежду на процветание населения в будущем. Тем временем Сенку и несколько его товарищей спешат к Амазонии в Южной Америке — эпицентру воздействия луча окаменения — чтобы создать Город Сверхсплавов и продвинуть свой проект космического корабля.\n\nОпасные враги продолжают преследовать Сенку и его спутников, и это гонка со временем, чтобы добраться до сердца густой Амазонии. По мере того, как неожиданные союзники и научные разработки подпитывают этот этап их путешествия, Сенку как никогда близок к тому, чтобы наконец разгадать тайну феномена окаменения.",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636857037.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636857037.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636857037.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636857037.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636857037.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636857037.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 7
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 9.03266538501352
            },
            {
                "title": "Доктор Стоун: Научное будущее | Часть 3",
                "anime_url": "doktor-stoun-nauchnoe-buduschee-chast-3",
                "anime_id": 23710,
                "anime_status": {
                    "value": 0,
                    "title": "вышел",
                    "alias": "released",
                    "class_name": ""
                },
                "year": 2026,
                "description": "Заключительная глава величайшего научного приключения. Сэнку Исигами и его верные соратники из «Царства Науки» выходят на финишную прямую в своей миссии по возрождению человечества. После завершения строительства космического корабля герои отправляются туда, где всё началось — на Луну. Именно там их ждет встреча с таинственным Вопрошателем, существом, ответственным за окаменение Земли тысячи лет назад. В этом решающем противостоянии Сэнку придется использовать весь накопленный багаж знаний, чтобы переиграть противника, чей интеллект кажется запредельным, и обеспечить будущее для всей цивилизации.",
                "type": {
                    "name": "Сериал",
                    "value": 1,
                    "shortname": "ТВ",
                    "alias": "tv"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636923911.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636923911.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636923911.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636923911.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636923911.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636923911.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 8
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": 8.91317926286084
            },
            {
                "title": "Доктор Стоун: Терраформирование",
                "anime_url": "doktor-stoun-terraformirovanie",
                "anime_id": 30861,
                "anime_status": {
                    "value": 2,
                    "title": "анонс",
                    "alias": "announcement",
                    "class_name": "attention"
                },
                "year": 0,
                "description": "Продолжение «Доктор Стоун: Научное будущее. Часть 3». Сюжет охватит ваншот, вошедший в 27-й том оригинальной манги.",
                "type": {
                    "name": "Неизвестно",
                    "value": 0,
                    "shortname": "Неизвестно",
                    "alias": "unknown"
                },
                "poster": {
                    "fullsize": "//imgproxy.yani.tv/posters/full/1636987410.jpg",
                    "big": "//imgproxy.yani.tv/posters/big/1636987410.webp",
                    "small": "//imgproxy.yani.tv/posters/small/1636987410.webp",
                    "medium": "//imgproxy.yani.tv/posters/medium/1636987410.webp",
                    "huge": "//imgproxy.yani.tv/posters/huge/1636987410.avif",
                    "mega": "//imgproxy.yani.tv/posters/mega/1636987410.avif"
                },
                "data": {
                    "text": "продолжение",
                    "id": 3758,
                    "index": 9
                },
                "user": {
                    "list": {
                        "list": null,
                        "is_fav": false
                    }
                },
                "rating": null
            }
        ]
    }
    """

    assert (
        anime.viewing_order[0].get_anime_url_full()
        == get_anime_by_url("doktor-stoun").get_anime_url_full()
    )
    assert anime == get_anime_by_url(
        "https://ru.yummyani.me/catalog/item/doktor-stoun-nauchnoe-buduschee-chast-2"
    )
    assert anime == get_anime_by_url("doktor-stoun-nauchnoe-buduschee-chast-2")
    assert (
        anime.get_anime_url_full()
        == f"{URL_BASE}/catalog/item/doktor-stoun-nauchnoe-buduschee-chast-2"
    )
    assert anime.get_anime_url_full() == URL_ANIME_FORMAT.format(
        name="doktor-stoun-nauchnoe-buduschee-chast-2"
    )
    assert anime.get_anime_url_full() == URL_ANIME_FORMAT.format(name=anime.anime_url)

    # TODO:
    # print(get_anime_by_url("https://site.yummyani.me/catalog/item/doktor-stoun-nauchnoe-buduschee-chast-2").episodes)
    # # Episodes(count=12, aired=7, next_date_secs=1756386000, next_date=datetime.datetime(2025, 8, 28, 18, 0))
    #
    # print(get_anime_by_url("dvoryanstvo").episodes)
    # # Episodes(count=13, aired=13, next_date_secs=0, next_date=datetime.datetime(1970, 1, 1, 5, 0))
    #
    # print(get_anime_by_url("castlevania").episodes)
    # # Episodes(count=4, aired=4, next_date_secs=0, next_date=datetime.datetime(1970, 1, 1, 5, 0))
    #
    # print(get_anime_by_url("https://site.yummyani.me/catalog/item/istorii-ran-chast-zheleznaya-krov").episodes)
    # # Episodes(count=1, aired=1, next_date_secs=0, next_date=datetime.datetime(1970, 1, 1, 5, 0))
