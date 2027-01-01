#!/usr/bin/env python3
# -*- coding: utf-8 -*-

__author__ = "ipetrash"


import time

from dataclasses import dataclass
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from common import do_get, get_text


@dataclass
class Bookmark:
    title: str
    url: str
    status: str


def get_bookmarks_v1(user_id: int) -> list[Bookmark]:
    _ = do_get(f"https://ranobehub.org/user/{user_id}/library")
    rs = do_get(f"https://ranobehub.org/api/get/user/{user_id}/rate")

    items = []
    for relation in rs.json()["data"]["relations"]:
        ranobe = relation["ranobe"]
        title = ranobe["names"]["rus"]
        url = ranobe["url"]

        status = relation["status"]["title"]

        items.append(
            Bookmark(
                title=title,
                url=url,
                status=status,
            )
        )

    return items


def get_bookmarks_v2(user_id: int) -> list[Bookmark]:
    items: list[Bookmark] = []

    url: str = f"https://ranobehub.org/user/{user_id}?tab=library"

    while True:
        print(f"Загрузка страницы {url!r}")

        rs = do_get(url)
        soup = BeautifulSoup(rs.content, "html.parser")

        for item in soup.select(".profile-library-card"):
            title: str = get_text(item.select_one("h3[data-book-transition-title]"))

            rel_url: str = item.select_one("a[href]")["href"]
            abs_url: str = urljoin(rs.url, rel_url)

            status: str = get_text(
                item.select_one('[data-slot="badge"][data-variant="secondary"]')
            )
            if status not in ("Запланировано", "Прочитано"):
                raise Exception(f"Не поддерживаемый статус {status!r}")

            items.append(
                Bookmark(
                    title=title,
                    url=abs_url,
                    status=status,
                )
            )

        nav_buttons = soup.select('nav.pagination > [data-slot="button"]')
        if nav_buttons and len(nav_buttons) == 2 and nav_buttons[1].attrs.get("href"):
            rel_url: str = nav_buttons[1].attrs.get("href")
            next_url: str = urljoin(rs.url, rel_url)

            time.sleep(1)
            url = next_url
            continue

        break

    return items


def get_bookmarks(user_id: int) -> list[Bookmark]:
    try:
        return get_bookmarks_v2(user_id)
    except Exception:
        return get_bookmarks_v1(user_id)


if __name__ == "__main__":
    user_id = 19803
    bookmarks = get_bookmarks(user_id)
    max_width: int = len(str(len(bookmarks)))  # 70 -> 2
    print(f"Bookmarks ({len(bookmarks)}):")
    for i, bookmark in enumerate(bookmarks, 1):
        print(f"    {i:{max_width}}. {bookmark}")
    """
    Bookmarks (70):
         1. Bookmark(title='Да будет благословен этот прекрасный мир! Йоримичи', url='https://ranobehub.org/ranobe/979-konosuba-detour', status='Запланировано')
         2. Bookmark(title='Пространственная ферма в ином мире', url='https://ranobehub.org/ranobe/420-bringing-the-farm-to-live-in-another-world', status='Запланировано')
         3. Bookmark(title='Это настоящий охотник? (Новелла)', url='https://ranobehub.org/ranobe/1907-is-this-hunter-for-real', status='Запланировано')
         4. Bookmark(title='Это точно герой?', url='https://ranobehub.org/ranobe/1576-is-this-hero-for-real', status='Запланировано')
         5. Bookmark(title='Владея Ничем', url='https://ranobehub.org/ranobe/419-possessing-nothing', status='Прочитано')
         6. Bookmark(title='Выживание в игре за Варвара', url='https://ranobehub.org/ranobe/1297-surviving-the-game-as-a-barbarian', status='Запланировано')
         7. Bookmark(title='Реинкарнация безработного: История о приключениях в другом мире (W)', url='https://ranobehub.org/ranobe/168-reincarnation-of-the-unemployed', status='Прочитано')
         8. Bookmark(title='Суперзвезды будущего', url='https://ranobehub.org/ranobe/265-superstars-of-tomorrow', status='Прочитано')
         9. Bookmark(title='О моём перерождении в слизь', url='https://ranobehub.org/ranobe/47-regarding-reincarnated-to-slime', status='Прочитано')
        10. Bookmark(title='Герой, с ухмылкой идущий по тропе мести', url='https://ranobehub.org/ranobe/777-the-hero-is-walking-the-second-time-on-the-path-of-veng', status='Запланировано')
        11. Bookmark(title='Главный герой Скрывает свою Силу', url='https://ranobehub.org/ranobe/277-main-character-hides-his-strength', status='Запланировано')
        12. Bookmark(title='Все любят большие с...сундуки!', url='https://ranobehub.org/ranobe/793-everybody-loves-large-chests', status='Запланировано')
        13. Bookmark(title='Противостояние Святого', url='https://ranobehub.org/ranobe/70-renegade-immortal', status='Запланировано')
        14. Bookmark(title='Родословная королевства', url='https://ranobehub.org/ranobe/495-kingdoms-bloodline', status='Запланировано')
        15. Bookmark(title='Идеальный забег', url='https://ranobehub.org/ranobe/1121-the-perfect-run', status='Запланировано')
        16. Bookmark(title='Преподобный Гу', url='https://ranobehub.org/ranobe/696-daoist-gu-1', status='Запланировано')
        17. Bookmark(title='Лунный свет', url='https://ranobehub.org/ranobe/294-moonlight', status='Прочитано')
        18. Bookmark(title='Ублюдок FFF Ранга', url='https://ranobehub.org/ranobe/494-fff-class-trashero', status='Прочитано')
        19. Bookmark(title='Рыцари и Магия', url='https://ranobehub.org/ranobe/551-knights-and-magic', status='Запланировано')
        20. Bookmark(title='Некромант города Сеул', url='https://ranobehub.org/ranobe/282-seoul-stations-necromancer', status='Прочитано')
        21. Bookmark(title='Система теней', url='https://ranobehub.org/ranobe/514-shadow-hack', status='Запланировано')
        22. Bookmark(title='Возрождение Наноманта — Я стала Снежной Девочкой?', url='https://ranobehub.org/ranobe/714-nanomancer-reborn-ive-become-a-snow-girl-nr-ibasg', status='Запланировано')
        23. Bookmark(title='Реинкарнатор', url='https://ranobehub.org/ranobe/85-reincarnator', status='Запланировано')
        24. Bookmark(title='Поднятие уровня в одиночку', url='https://ranobehub.org/ranobe/393-solo-leveling', status='Прочитано')
        25. Bookmark(title='Хвала Орку!', url='https://ranobehub.org/ranobe/66-praise-the-orc', status='Прочитано')
        26. Bookmark(title='В конечном счёте я стану твоей: История Саяки Саэки', url='https://ranobehub.org/ranobe/913-yagate-kimi-ni-naru-saeki-sayaka-ni-tsuite', status='Прочитано')
        27. Bookmark(title='О неуёмной девчонке и её постоянном соперничестве со мной, перерождённым', url='https://ranobehub.org/ranobe/424-about-the-reckless-girl-who-kept-challenging-a-reborn-m', status='Прочитано')
        28. Bookmark(title='Происшествие 16 марта', url='https://ranobehub.org/ranobe/471-316-incident-outside-the', status='Прочитано')
        29. Bookmark(title='София, как же ты глупа', url='https://ranobehub.org/ranobe/745-sophia-how-foolish-you-are', status='Прочитано')
        30. Bookmark(title='Девушка, которая считает это реальностью', url='https://ranobehub.org/ranobe/740-a-girl-who-recognizes-it-as-reality', status='Прочитано')
        31. Bookmark(title='Комната ведьмы Апреля', url='https://ranobehub.org/ranobe/472-the-room-of-the-witch-of-april', status='Прочитано')
        32. Bookmark(title='Кошка и дракон', url='https://ranobehub.org/ranobe/986-the-cat-and-the-dragon', status='Прочитано')
        33. Bookmark(title='Синяя птица, красная птица', url='https://ranobehub.org/ranobe/739-bluebird-redbird', status='Прочитано')
        34. Bookmark(title='Непутевый ученик в школе магии', url='https://ranobehub.org/ranobe/19-the-irregular-at-magic-high-school', status='Прочитано')
        35. Bookmark(title='Расколотая битвой синева небес', url='https://ranobehub.org/ranobe/258-battle-through-the-heavens', status='Запланировано')
        36. Bookmark(title='Магия вернувшегося должна быть особенной', url='https://ranobehub.org/ranobe/670-a-returners-magic-should-be-special', status='Прочитано')
        37. Bookmark(title='Каждый возвращается домой', url='https://ranobehub.org/ranobe/275-everyone-else-is-a-returnee', status='Прочитано')
        38. Bookmark(title='Я переродился в ничто', url='https://ranobehub.org/ranobe/204-i-reincarnated-for-nothing', status='Прочитано')
        39. Bookmark(title='Пришествие Архимага', url='https://ranobehub.org/ranobe/422-advent-of-the-archmage', status='Прочитано')
        40. Bookmark(title='Восстание легиона нежити', url='https://ranobehub.org/ranobe/505-rise-of-the-undead-legion', status='Запланировано')
        41. Bookmark(title='Освободите эту Ведьму', url='https://ranobehub.org/ranobe/40-release-that-witch', status='Запланировано')
        42. Bookmark(title='Низкоразмерная Игра', url='https://ranobehub.org/ranobe/531-low-dimensional-game', status='Запланировано')
        43. Bookmark(title='Сильнейшая Система Убийцы Драконов', url='https://ranobehub.org/ranobe/711-super-dragon-slaughtering-system', status='Запланировано')
        44. Bookmark(title='Я не отдам его какой-то “Святой”!', url='https://ranobehub.org/ranobe/741-i-wont-hand-him-over-to-some-saint', status='Прочитано')
        45. Bookmark(title='Мой герой', url='https://ranobehub.org/ranobe/743-my-hero', status='Прочитано')
        46. Bookmark(title='Мать Ученья', url='https://ranobehub.org/ranobe/701-mother-of-learning', status='Прочитано')
        47. Bookmark(title='Я попала в игру для девочек, но стала слишком злой', url='https://ranobehub.org/ranobe/748-otome-game-ni-tensei-shita-ga-watashi-wa-akuyaku-ni-na', status='Прочитано')
        48. Bookmark(title='Червь', url='https://ranobehub.org/ranobe/703-worm', status='Запланировано')
        49. Bookmark(title='Игрок, который вернулся спустя 10 000 лет', url='https://ranobehub.org/ranobe/416-player-who-returned-10000-years-later', status='Прочитано')
        50. Bookmark(title='Даже у этого придурка есть своя история!', url='https://ranobehub.org/ranobe/245-ano-orokamono-ni-mo-kyakkou-wo', status='Прочитано')
        51. Bookmark(title='Одариваем этот замечательный мир Взрывами!', url='https://ranobehub.org/ranobe/230-continued-gifting-this-wonderful-world-with-explosions', status='Прочитано')
        52. Bookmark(title='Повелитель тьмы на подработке!', url='https://ranobehub.org/ranobe/323-the-devil-is-a-part-timer', status='Запланировано')
        53. Bookmark(title='Маг, поедающий книги', url='https://ranobehub.org/ranobe/65-the-book-eating-magician', status='Прочитано')
        54. Bookmark(title='Руководство гениального принца по вызволению страны из долгов (пора и родину продать)', url='https://ranobehub.org/ranobe/794-the-genius-princes-guide-to-raising-a-nation-out-of-de', status='Запланировано')
        55. Bookmark(title='Посоветуемся же с этим демоном в маске!', url='https://ranobehub.org/ranobe/231-consulting-with-this-masked-devil', status='Прочитано')
        56. Bookmark(title='Детектив-медиум Якумо: Другие файлы', url='https://ranobehub.org/ranobe/664-psychic-detective-yakumo-another-files', status='Запланировано')
        57. Bookmark(title='Детектив-медиум Якумо: Секретные файлы — bonds', url='https://ranobehub.org/ranobe/665-psychic-detective-yakumo-secret-files-bonds', status='Прочитано')
        58. Bookmark(title='Чернокнижник в Мире Магов', url='https://ranobehub.org/ranobe/34-warlock-of-the-magus-world', status='Прочитано')
        59. Bookmark(title='Маг на полную ставку', url='https://ranobehub.org/ranobe/78-versatile-mage', status='Запланировано')
        60. Bookmark(title='Безумец, который продает нормальность', url='https://ranobehub.org/ranobe/1147-a-madman-who-sells-normality', status='Прочитано')
        61. Bookmark(title='Безголовая злодейка', url='https://ranobehub.org/ranobe/747-headless-villainess', status='Прочитано')
        62. Bookmark(title='Сама того не заметив, я достигла максимального уровня, пока убивала слаймов на протяжении 300 лет.', url='https://ranobehub.org/ranobe/502-while-killing-slimes-for-300-years-i-became-the-max-le', status='Запланировано')
        63. Bookmark(title='Да, я паук, и что же? (WN)', url='https://ranobehub.org/ranobe/101-im-a-spider-so-what', status='Прочитано')
        64. Bookmark(title='Легендарный механик', url='https://ranobehub.org/ranobe/448-the-legendary-mechanic', status='Запланировано')
        65. Bookmark(title='Кровь Триединства — Reborn on the Mars', url='https://ranobehub.org/ranobe/639-trinity-blood-reborn-on-the-mars', status='Прочитано')
        66. Bookmark(title='Легендарный лунный скульптор', url='https://ranobehub.org/ranobe/92-the-legendary-moonlight-sculptor', status='Прочитано')
        67. Bookmark(title='Да будет благословен этот прекрасный мир!', url='https://ranobehub.org/ranobe/131-gods-blessing-on-this-wonderful-world', status='Прочитано')
        68. Bookmark(title='Кровь Триединства.  Rage Against the Moons', url='https://ranobehub.org/ranobe/638-trinity-blood', status='Прочитано')
        69. Bookmark(title='Во всеоружии', url='https://ranobehub.org/ranobe/345-overgeared', status='Запланировано')
        70. Bookmark(title='Мир Бога и Дьявола', url='https://ranobehub.org/ranobe/72-god-and-devil-world', status='Прочитано')
    """
