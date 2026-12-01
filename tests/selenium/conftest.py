"""Selenium WebDriver fixture.

Selenium Manager (bundled with selenium>=4.11) downloads the matching driver
automatically - no manual chromedriver setup needed.
  Headed run for the video:   SELENIUM_HEADED=1 pytest tests/selenium -v
  Other browser:              SELENIUM_BROWSER=firefox pytest tests/selenium
"""
import pytest
from selenium import webdriver

from config import settings
from conftest import failed, shot_path


def _make_driver():
    name = settings.SELENIUM_BROWSER.lower()
    if name == "firefox":
        opts = webdriver.FirefoxOptions()
        if not settings.SELENIUM_HEADED:
            opts.add_argument("-headless")
        return webdriver.Firefox(options=opts)
    opts = webdriver.EdgeOptions() if name == "edge" else webdriver.ChromeOptions()
    if not settings.SELENIUM_HEADED:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("--disable-search-engine-choice-screen")
    return webdriver.Edge(options=opts) if name == "edge" else webdriver.Chrome(options=opts)


@pytest.fixture
def driver(request):
    """A fresh browser per test = fresh localStorage = seed data (isolation)."""
    drv = _make_driver()
    drv.set_window_size(1366, 900)
    yield drv
    if failed(request):
        drv.save_screenshot(str(shot_path(request, "selenium")))
    drv.quit()
