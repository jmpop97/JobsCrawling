from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag

from ..domain.job import Job
from ..domain.repository import JobRepository


class SaraminJobRepository(JobRepository):
    BASE_URL = "https://www.saramin.co.kr"
    JOB_PATH = "/zf_user/jobs/list/domestic"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    }
    DEFAULT_PARAMS = {
        "page": "1",
        "loc_mcd": "101000",
        "cat_mcls": "2",
        "loc_cd": "102500",
        "search_optional_item": "n",
        "search_done": "y",
        "panel_count": "y",
        "preview": "y",
        "isAjaxRequest": "0",
        "page_count": "50",
        "sort": "RL",
        "type": "domestic",
        "is_param": "1",
        "isSearchResultEmpty": "1",
        "isSectionHome": "0",
        "searchParamCount": "3",
    }

    def __init__(
        self,
        *,
        params: Mapping[str, str] | None = None,
        session: requests.Session | None = None,
    ) -> None:
        self._params = dict(self.DEFAULT_PARAMS)
        if params:
            for key, value in params.items():
                if value:
                    self._params[key] = value
        self._session = session or requests.Session()

    def list_jobs(self) -> Iterable[Job]:
        response = self._session.get(
            f"{self.BASE_URL}{self.JOB_PATH}",
            params=self._params,
            headers=self.HEADERS,
            timeout=15,
        )
        response.raise_for_status()
        response.encoding = response.encoding or response.apparent_encoding or "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        jobs: list[Job] = []
        # Saramin list items are keyed by <div id="rec-<job_id>" class="list_item">.
        for item in soup.select("div.list_item"):
            job = self._parse_item(item)
            if job:
                jobs.append(job)
        return jobs

    def _dump_html(self, html: str) -> None:
        try:
            out_dir = Path("html")
            out_dir.mkdir(parents=True, exist_ok=True)
            page = str(self._params.get("page") or "1")
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            out_path = out_dir / f"saramin_page{page}_{ts}.html"
            out_path.write_text(html, encoding="utf-8")
        except OSError:
            # Best-effort: don't break crawling if disk is read-only/full, etc.
            return

    def _parse_item(self, item: Tag) -> Job | None:
        raw_id = (item.get("id") or "").strip()
        if not raw_id.startswith("rec-"):
            return None
        job_id = raw_id[4:]
        if not job_id:
            return None

        title_element = item.select_one("div.job_tit a span")
        company_element = item.select_one("div.company_nm a.str_tit, div.company_nm span.str_tit")
        location_element = item.select_one("div.recruit_info p.work_place")
        career_element = item.select_one("div.recruit_info p.career")
        education_element = item.select_one("div.recruit_info p.education")
        deadline_element = item.select_one("div.support_info span.date")
        posted_element = item.select_one("div.support_info span.deadlines")
        link_element = item.select_one("div.job_tit a")
        tag_elements = item.select("div.job_meta span.job_sector span")

        title = self._text(title_element)
        company = self._text(company_element)
        location = self._text(location_element)
        career = self._text(career_element)
        education = self._text(education_element)
        deadline = self._text(deadline_element)
        posted = self._text(posted_element)
        link = ""
        if link_element and link_element.get("href"):
            link = urljoin(self.BASE_URL, link_element["href"])

        if not (job_id and title and company):
            return None

        tags = tuple(
            tag.get_text(strip=True)
            for tag in tag_elements
            if tag and tag.get_text(strip=True)
        )

        return Job(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            career=career,
            education=education,
            link=link,
            posted=posted,
            deadline=deadline,
            tags=tags,
        )

    @staticmethod
    def _text(element: Tag | None) -> str:
        return element.get_text(strip=True) if element else ""
