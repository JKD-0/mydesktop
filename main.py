import json
import sys
import ctypes
import urllib.request
import urllib.error
import urllib.parse
from ctypes import wintypes
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import QApplication,QWidget, QLabel, QGridLayout,QPushButton,QSystemTrayIcon,QMenu,QSpinBox
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon

#card--->桌面看的
#window--->管理card的窗口

path=Path(__file__).parent
path_data = path / "data.json"
path_ico = path / "icon.ico"

weather_names = {
    0: "晴", 1: "晴间多云", 2: "多云", 3: "阴",
    45: "雾", 48: "雾凇",
    51: "小毛毛雨", 53: "毛毛雨", 55: "大毛毛雨",
    56: "冻毛毛雨", 57: "强冻毛毛雨",
    61: "小雨", 63: "中雨", 65: "大雨",
    66: "冻雨", 67: "强冻雨",
    71: "小雪", 73: "中雪", 75: "大雪", 77: "雪粒",
    80: "小阵雨", 81: "阵雨", 82: "强阵雨",
    85: "小阵雪", 86: "强阵雪",
    95: "雷阵雨", 96: "雷阵雨伴小冰雹", 99: "雷阵雨伴大冰雹",
}

#Win32 的常量
HWND_BOTTOM = 1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010

#声明参数类型
#64 位下窗口句柄是 8 字节，不声明的话 ctypes 默认按 32 位整数传，句柄会被截断
user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint,
]
user32.SetWindowPos.restype = wintypes.BOOL

main_process = QApplication(sys.argv)

#进程锁，防止重复创建
###

def finding_screen(screen_name):
    for screen in main_process.screens():
        if screen.name() == screen_name:
            return screen
    return main_process.primaryScreen()

showing_screen = finding_screen("NE180QDM-NM2")
area = showing_screen.availableGeometry()

main_screen_height = main_process.primaryScreen().size().height()
main_screen_width = main_process.primaryScreen().size().width()

window_height = int(main_screen_height * 0.8)
window_width = int(main_screen_width * 0.5)

main_window = QWidget()
main_window.setWindowTitle("My Desktop")
main_window.resize(window_width, window_height)

main_window_layout = QGridLayout(main_window)
main_window_layout.setContentsMargins(10, 10, 10, 10)

main_process.setQuitOnLastWindowClosed(False)

#创建后台托盘图标
back_icon = QSystemTrayIcon(main_window)
back_icon.setIcon(QIcon(str(path_ico)))
back_icon.setToolTip("My Desktop")

choicing_card_index = 1
def change_choice_card():
    global choicing_card_index
    choicing_card_index = ((choicing_card_index) % len(cards))+1
    choicing_card_change_button.setText(f"Choicing Card:{choicing_card_index}_{read_card(choicing_card_index)['title']}")
    x_input.setValue(int(read_card(choicing_card_index)['x']))
    y_input.setValue(int(read_card(choicing_card_index)['y']))

def card_go_up():
    global choicing_card_index
    change_card_y(read_card(choicing_card_index)["y"]-ratelist[rate_index])
    y_input.setValue(int(read_card(choicing_card_index)['y']))

def card_go_down():
    global choicing_card_index
    change_card_y(read_card(choicing_card_index)["y"]+ratelist[rate_index])
    y_input.setValue(int(read_card(choicing_card_index)['y']))

def card_go_left():
    global choicing_card_index
    change_card_x(read_card(choicing_card_index)["x"]-ratelist[rate_index])
    x_input.setValue(int(read_card(choicing_card_index)['x']))

def card_go_right():
    global choicing_card_index
    change_card_x(read_card(choicing_card_index)["x"]+ratelist[rate_index])
    x_input.setValue(int(read_card(choicing_card_index)['x']))

ratelist = [1, 5, 10, 20, 50]
rate_index = 0
def change_moving_rate():
    global rate_index
    rate_index = (rate_index + 1) % len(ratelist)
    rate_change_button.setText(f"Moving Rate:{ratelist[rate_index]}")

def change_card_title_visiable():
    now_sitting_to=not(read_sitting("title_visible"))
    write_sitting("title_visible",now_sitting_to)
    for card in builded_cards:
        if card.property("card_type")=="clock":
            continue
        card.findChild(QLabel, "card_title").setVisible(now_sitting_to)
        main_process.processEvents()
        card.adjustSize()

def change_card_inner_title_visiable():
    now_sitting_to=not(read_sitting("inner_title_visible"))
    write_sitting("inner_title_visible",now_sitting_to)
    for card in builded_cards:
        if card.property("card_type")=="clock":
            continue
        for title in card.findChildren(QLabel,"info_title"):
            title.setVisible(now_sitting_to)
        main_process.processEvents()
        card.adjustSize()

#json读写
def read_full_data_json():
    with open(path_data, "r", encoding="utf-8") as f:
        full_data_json = json.load(f)
    return full_data_json

def read_sittings():
    return read_full_data_json()["sittings"]

def read_sitting(sittting_name):
    return read_sittings()[sittting_name]

def read_card(card_index):
    full_data_json = read_full_data_json()
    for card in full_data_json["cards"]:
        if card["index"] == card_index:
            return card

def write_full_json(full_data_json):
    with open(path_data, "w", encoding="utf-8") as f:
        json.dump(full_data_json, f, ensure_ascii=False, indent=4)

def write_card(card_index,info_name,new_value):
    card=read_card(card_index)
    card[info_name]=new_value
    full_data_json = read_full_data_json()
    full_data_json["cards"][card_index-1]=card
    write_full_json(full_data_json)

def write_sitting(sitting_name,value):
    sittings=read_sittings()
    sittings[sitting_name]=value
    full_data_json = read_full_data_json()
    full_data_json["sittings"]=sittings
    write_full_json(full_data_json)

#绘制card
def build_base_card(card_index):
    card_data = read_card(card_index)
    card = QWidget()
    card.setObjectName("card")
    if card_data["ontop"] and read_sitting("ontop"):
        card.setWindowFlags(
            Qt.FramelessWindowHint           #去掉标题栏
            | Qt.Tool                        #不进任务栏
            | Qt.WindowStaysOnTopHint        #请求置 顶
            | Qt.WindowTransparentForInput)  #不吃鼠标
    else:
        card.setWindowFlags(
            Qt.FramelessWindowHint           #去掉标题栏
            | Qt.Tool                        #不进任务栏
            | Qt.WindowStaysOnBottomHint     #请求置 底
            | Qt.WindowTransparentForInput)  #不吃鼠标
    card.setAttribute(Qt.WA_TranslucentBackground)#背景
    card_layout = QGridLayout(card)
    card_layout.setContentsMargins(0, 0, 0, 0)#内部组件距离
    card_background = QWidget(card)
    card_background.setObjectName("card_background")
    background_color=read_sitting("background_rgb")+","+read_sitting("background_opacity")
    card_background.setStyleSheet(f"""#card_background {{
            background-color: rgba({background_color});
            border-radius: 10px;}}""")
    card_layout.addWidget(card_background)
    card_title = QLabel(card_data["title"],card_background)
    card_title.setObjectName("card_title")
    if card_data.get("title_style") is not None:
        card_title.setStyleSheet(read_card(card_index)["title_style"])
    else:
        card_title.setStyleSheet("color:rgba(232, 234, 240, 0.55); background: transparent;")
    card_title.setVisible(read_sitting("title_visible"))
    card_inner_layout = QGridLayout(card_background)
    card_inner_layout.setContentsMargins(20, 16, 20, 16)
    card_inner_layout.setSpacing(6)
    card_info_layout = QGridLayout()
    card_inner_layout.addWidget(card_title, 0, 0)
    card_inner_layout.addLayout(card_info_layout, 1, 0)
    if card_data.get("info") is not None:
        card_info = QLabel(card_data["info"], card_background)
        card_info.setObjectName("card_info")
        card_info.setWordWrap(True)
        card_info_layout.addWidget(card_info, 0, 0)
    if card_data.get("info_style") is not None:
        card_info.setStyleSheet(read_card(card_index)["info_style"])
    card.adjustSize()
    card.move(area.x() + card_data["x"], area.y() + card_data["y"])
    card.setProperty("card_type", card_data.get("type"))
    card.setProperty("card_index", card_data.get("index"))
    return card

def find_card_type(type):
    for card in builded_cards:
        if card.property("card_type")==type:
            return card
    return None

def refreah_clock():
    clock_card = find_card_type("clock")
    if clock_card is not None:
        clock_card.findChild(QLabel, "card_info").setText(datetime.now().strftime("%H:%M:%S"))
        clock_card.findChild(QLabel, "card_title").setVisible(False)
        if read_sitting("ontop"):
            to_top(clock_card)

def refresh_date():
    date_card = find_card_type("date")
    if date_card is not None:
        now=datetime.now()
        date_card.findChild(QLabel, "card_info").setText(f"{now.year}-{now.month}-{now.day}")
        date_card.findChild(QLabel, "card_title").setVisible(False)

def build_weather_url():
    return (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={read_sitting('weather_latitude')}"
        f"&longitude={read_sitting('weather_longitude')}"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        "&forecast_days=7"
        "&timezone=Asia%2FShanghai"
    )

def rebuild_weather_info():
    weather_url = build_weather_url()
    try:
        with urllib.request.urlopen(weather_url) as response:
            data = json.loads(response.read().decode())
            now_weather = data["current"]
            builded_now_weather_info = {}
            builded_now_weather_info["温度"] = now_weather.get("temperature_2m", "N/A")
            builded_now_weather_info["体感温度"] = now_weather.get("apparent_temperature", "N/A")
            builded_now_weather_info["湿度"] = now_weather.get("relative_humidity_2m", "N/A")
            builded_now_weather_info["天气"] = weather_names.get(now_weather.get("weather_code", "N/A"), "未知天气")
            builded_now_weather_info["风速"] = f"{now_weather.get('wind_speed_10m', 'N/A')/3.6:.1f} m/s"
            daily_weather = data["daily"]
            buidled_daily_weather_info = {}
            for i  in range(len(daily_weather["time"])):
                date = daily_weather["time"][i]
                buidled_daily_weather_info[date] = {
                    "天气": weather_names.get(daily_weather["weather_code"][i], "未知天气"),
                    "最高温度": daily_weather["temperature_2m_max"][i],
                    "最低温度": daily_weather["temperature_2m_min"][i],
                    "降水概率": f"{daily_weather['precipitation_probability_max'][i]}%"
                }
            return builded_now_weather_info,buidled_daily_weather_info
    except Exception as e:
        print(f"获取天气信息失败: {e}")
        return "获取天气信息失败"

def build_weather_frame():
    weather_card = find_card_type("weather")
    if weather_card is not None:
        info_box = weather_card.findChild(QWidget,"card_background").layout()
        today_title = QLabel("今日天气", weather_card)
        info_box.addWidget(today_title, 1,0)
        today_title.setObjectName("info_title")
        today_title.setVisible(read_sitting("inner_title_visible"))
        temp_label = QLabel("温度", weather_card)
        info_box.addWidget(temp_label, 2,1)
        feel_temp_label = QLabel("体感温度", weather_card)
        info_box.addWidget(feel_temp_label, 2,2)
        humidity_label = QLabel("湿度", weather_card)
        info_box.addWidget(humidity_label, 2,3)
        weather_label = QLabel("天气", weather_card)
        info_box.addWidget(weather_label, 2,4)
        wind_speed_label = QLabel("风速", weather_card)
        info_box.addWidget(wind_speed_label, 2,5)
        dividing_line = QLabel("—", weather_card)
        info_box.addWidget(dividing_line, 4,0)
        daily_title = QLabel("未来天气", weather_card)
        info_box.addWidget(daily_title, 5,0)
        daily_title.setObjectName("info_title")
        daily_title.setVisible(read_sitting("inner_title_visible"))
        daily_date_label = QLabel("天气", weather_card)
        info_box.addWidget(daily_date_label, 6,0)
        max_temp_label = QLabel("最高温度", weather_card)
        info_box.addWidget(max_temp_label, 7,0)
        min_temp_label = QLabel("最低温度", weather_card)
        info_box.addWidget(min_temp_label, 8,0)
        precipitation_label = QLabel("降水概率", weather_card)
        info_box.addWidget(precipitation_label, 9,0)

def refresh_weather():
    weather_card = find_card_type("weather")
    if weather_card is not None:
        now_weather_info, daily_weather_info = rebuild_weather_info()
        info_box = weather_card.findChild(QWidget,"card_background").layout()
        today_index = 1
        for value in now_weather_info.values():
            info_box.addWidget(QLabel(str(value), weather_card), 3, today_index)
            today_index += 1
        today_index = 1
        for date in daily_weather_info.keys():
            info_box.addWidget(QLabel(datetime.strptime(date, "%Y-%m-%d").strftime("%m-%d"), weather_card), 5, today_index)
            value_index_y = 6
            for value in daily_weather_info[date].values():
                info_box.addWidget(QLabel(str(value),weather_card),value_index_y,today_index)
                value_index_y += 1
            today_index += 1
                
def to_top(card):
    hwnd = int(card.winId())
    user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

def to_buttom(card):
    hwnd = int(card.winId())
    user32.SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

def quit_back():
    back_icon.hide()
    main_process.quit()

def show_main_window():
    main_window.show()
    main_window.raise_()

def main_window_back(reason):
    if reason==QSystemTrayIcon.ActivationReason.DoubleClick:
        show_main_window()

def change_card_x(x):
    global choicing_card_index
    write_card(choicing_card_index,"x",x)
    builded_cards[choicing_card_index-1].move(area.x() + read_card(choicing_card_index)["x"], area.y() + read_card(choicing_card_index)["y"])

def change_card_y(y):
    global choicing_card_index
    write_card(choicing_card_index,"y",y)
    builded_cards[choicing_card_index-1].move(area.x() + read_card(choicing_card_index)["x"], area.y() + read_card(choicing_card_index)["y"])

def change_card_ontop(card_index):
    card=builded_cards[card_index-1]
    now_ontop=not(read_card(card_index)["ontop"])
    write_card(card_index,"ontop",now_ontop)
    if now_ontop and read_sitting("ontop"):
        card.setWindowFlags(
            Qt.FramelessWindowHint           #去掉标题栏
            | Qt.Tool                        #不进任务栏
            | Qt.WindowStaysOnTopHint        #请求置顶
            | Qt.WindowTransparentForInput)  #不吃鼠标
    else:
        card.setWindowFlags(
            Qt.FramelessWindowHint           #去掉标题栏
            | Qt.Tool                        #不进任务栏
            | Qt.WindowStaysOnBottomHint     #请求置底
            | Qt.WindowTransparentForInput)  #不吃鼠标
    card.show()

def set_card_middle(card_index):
    card = builded_cards[card_index-1]
    change_card_x((area.width() - card.width()) // 2)
    change_card_y((area.height() - card.height()) // 2)
    y_input.setValue(int(read_card(choicing_card_index)['y']))
    x_input.setValue(int(read_card(choicing_card_index)['x']))
    card.move(area.x() + (area.width() - card.width()) // 2, area.y() + (area.height() - card.height()) // 2)

#桌面card的名称列表，用于记录有了哪些card
cards=[]
for card in read_full_data_json()["cards"]:#why
    cards.append(card["index"])

builded_cards=[]
for card_index in cards:
    card = build_base_card(card_index)
    card.show()
    to_buttom(card)
    builded_cards.append(card)

refreah_clock()
refresh_date()
refresh_weather()
build_weather_frame()

clock_ticker = QTimer(main_process)
clock_ticker.timeout.connect(refreah_clock)
clock_ticker.start(1000)

date_ticker = QTimer(main_process)
date_ticker.timeout.connect(refresh_date)
date_ticker.start(1000*60)

#创建按钮
up_button = QPushButton("↑", main_window)
main_window_layout.addWidget(up_button,0,1)
up_button.clicked.connect(card_go_up)

down_button = QPushButton("↓", main_window)
main_window_layout.addWidget(down_button,2,1)
down_button.clicked.connect(card_go_down)

left_button = QPushButton("←", main_window)
main_window_layout.addWidget(left_button,1,0)
left_button.clicked.connect(card_go_left)

right_button = QPushButton("→", main_window)
main_window_layout.addWidget(right_button,1,2)
right_button.clicked.connect(card_go_right)

rate_change_button = QPushButton(f"Moving Rate:{ratelist[rate_index]}", main_window)
main_window_layout.addWidget(rate_change_button,1,1)
rate_change_button.clicked.connect(change_moving_rate)

choicing_card_change_button = QPushButton(f"Choicing Card:{choicing_card_index}_{read_card(choicing_card_index)['title']}", main_window)
main_window_layout.addWidget(choicing_card_change_button,2,2)
choicing_card_change_button.clicked.connect(change_choice_card)

change_title_visiable_button_layout = QGridLayout()
main_window_layout.addLayout(change_title_visiable_button_layout,0,0)

change_card_title_visiable_button = QPushButton("change card title visiable")
change_title_visiable_button_layout.addWidget(change_card_title_visiable_button,0,0)
change_card_title_visiable_button.clicked.connect(change_card_title_visiable)

change_card_inner_title_visiable_button = QPushButton("change card inner title visiable")
change_title_visiable_button_layout.addWidget(change_card_inner_title_visiable_button,0,1)
change_card_inner_title_visiable_button.clicked.connect(change_card_inner_title_visiable)

top_showing_button = QPushButton("change card top showing", main_window)
main_window_layout.addWidget(top_showing_button,2,0)
top_showing_button.clicked.connect(lambda: change_card_ontop(choicing_card_index))

#x,y值展示
xy_label = QWidget(main_window)
main_window_layout.addWidget(xy_label,0,2)
xy_label_layout = QGridLayout(xy_label)

x_text = QLabel("x:", main_window)
xy_label_layout.addWidget(x_text,0,1)
x_input = QSpinBox(main_window)
x_input.setButtonSymbols(QSpinBox.NoButtons)
x_input.setRange(-10000,10000)
x_input.setValue(int(read_card(choicing_card_index)["x"]))
xy_label_layout.addWidget(x_input,0,2)
x_input.editingFinished.connect(lambda: change_card_x(x_input.value()))

y_text = QLabel("y:", main_window)
xy_label_layout.addWidget(y_text,0,3)
y_input = QSpinBox(main_window)
y_input.setButtonSymbols(QSpinBox.NoButtons)
y_input.setRange(-10000,10000)
y_input.setValue(int(read_card(choicing_card_index)["y"]))
xy_label_layout.addWidget(y_input,0,4)
y_input.editingFinished.connect(lambda: change_card_y(y_input.value()))

setmiddle_button = QPushButton("set middle", main_window)
xy_label_layout.addWidget(setmiddle_button,0,5)
setmiddle_button.clicked.connect(lambda: set_card_middle(choicing_card_index))

main_window.show()

back_list=QMenu()
quit_action=back_list.addAction("退出")
back_icon.setContextMenu(back_list)
back_icon.show()
quit_action.triggered.connect(quit_back)

back_icon.activated.connect(main_window_back)

sys.exit(main_process.exec())