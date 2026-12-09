from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# 启动 Edge
driver = webdriver.Edge()
driver.maximize_window()

# 打开网页
driver.get("https://www.baidu.com")

# 百度新版首页：可见搜索框是 textarea#chat-textarea，旧的 #kw 被隐藏
# 等待任意一个“可见且可交互”的搜索框出现
wait = WebDriverWait(driver, 10)
def find_visible_box(d):
    for el in d.find_elements(By.CSS_SELECTOR, "#chat-textarea, #kw"):
        if el.is_displayed() and el.is_enabled():
            return el
    return False

search_box = wait.until(find_visible_box)
search_box.clear()
search_box.send_keys("Selenium")

# 直接回车搜索（比点击 #su 更稳，新版按钮也可能被隐藏）
search_box.send_keys(Keys.ENTER)

# 等待搜索结果加载
wait.until(EC.title_contains("Selenium"))
time.sleep(2)

# 截图
driver.save_screenshot("baidu_result.png")

# 关闭浏览器
driver.quit()
