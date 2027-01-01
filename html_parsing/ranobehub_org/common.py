#!/usr/bin/env python3
# -*- coding: utf-8 -*-

__author__ = "ipetrash"


import requests
from bs4 import Tag, BeautifulSoup
from requests.adapters import HTTPAdapter


from pathlib import Path

DIR: Path = Path(__file__).parent
PATH_LOGIN_PASSWORD: Path = DIR / "LOGIN_PASSWORD.txt"
if not PATH_LOGIN_PASSWORD.exists():
    raise FileNotFoundError(f"{PATH_LOGIN_PASSWORD} not found.")


class TimeoutHTTPAdapter(HTTPAdapter):
    def __init__(self, timeout, *args, **kwargs) -> None:
        self._timeout = timeout
        super().__init__(*args, **kwargs)

    def send(self, request, timeout=None, **kwargs):
        if timeout is None:
            timeout = self._timeout
        return super().send(request, timeout=timeout, **kwargs)


adapter = TimeoutHTTPAdapter(timeout=60)

session = requests.session()
session.mount("http://", adapter)
session.mount("https://", adapter)
session.headers["User-Agent"] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) "
    "Gecko/20100101 Firefox/113.0"
)


def do_request(method, url: str, *args, **kwargs) -> requests.Response:
    rs = method(url, *args, **kwargs)
    rs.raise_for_status()

    login_substr = "/login?returnTo"
    if login_substr not in url and login_substr in rs.url:
        print("Auth!")

        soup = BeautifulSoup(rs.content, "html.parser")

        payload: dict[str, str] = dict()
        for input_el in soup.select("form.auth-form input"):
            name = input_el.get("name")
            if name:
                payload[name] = input_el.get("value", "")

        login, password = PATH_LOGIN_PASSWORD.read_text(encoding="utf-8").splitlines()

        payload["email"] = login
        payload["password"] = password

        rs = do_post(rs.url, files={k: (None, v) for k, v in payload.items()})

    return rs


def do_get(url: str, *args, **kwargs) -> requests.Response:
    return do_request(session.get, url, *args, **kwargs)


def do_post(url: str, *args, **kwargs) -> requests.Response:
    return do_request(session.post, url, *args, **kwargs)


def get_text(el: Tag) -> str:
    for hidden in el.select('[aria-hidden="true"]'):
        hidden.decompose()

    text = el.get_text(strip=True)
    return text.replace("\xa0", " ")
