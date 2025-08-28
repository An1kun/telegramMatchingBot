from aiogram.fsm.state import StatesGroup, State


class Start(StatesGroup):
    choose_language = State()
    start_2 = State()
    start_3 = State()


class MainMenu(StatesGroup):
    choice = State()


class Reg(StatesGroup):
    name = State()
    age = State()
    photos = State()
    location = State()
    donor_or_recipient = State()


class Search(StatesGroup):
    pending_decision = State()


class Dev__Add_Photo(StatesGroup):
    user_id = State()
    photo = State()


class Language(StatesGroup):
    choose_language = State()


test_3_likee = State('test_3_likee')

show_liker_or_not = State('show_liker_or_not')
