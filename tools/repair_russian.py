#!/usr/bin/env python3
"""Restore Russian TSV rows whose Cyrillic text was replaced with question marks."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGLISH = ROOT / "localization" / "english.tsv"
RUSSIAN = ROOT / "localization" / "russian.tsv"

# English source text -> Russian translation. Repeated source phrases share one
# translation so branching versions of the same exchange stay consistent.
REPAIRS = {
    "Eh, Sleepy Cat?": "Эй, Сонная Кошка?",
    "Hello?": "Алло?",
    "What do you mean?": "Что ты имеешь в виду?",
    "I can't make it out.": "Не могу разобрать.",
    "Forget it.": "Забудь.",
    "Never mind.": "Неважно.",
    "nowhere": "нигде",
    "Maybe later.": "Может, позже.",
    "Wing Court Entrance": "Вход во двор Wing Court",
    "On second thoughts...": "Хотя, если подумать...",
    "interact": "взаимодействовать",
    "That's the spirit!": "Вот это настрой!",
    "Goodbye.": "До свидания.",
    "Ha! Some {GREEN}sliced cheese{WHITE} and {GREEN}crackers{WHITE}.": "Ха! {GREEN}Ломтики сыра{WHITE} и {GREEN}крекеры{WHITE}.",
    "Thanks.": "Спасибо.",
    "I used the {GREEN}fire door key{WHITE}.": "Я использовал {GREEN}ключ от пожарной двери{WHITE}.",
    "It's already unlocked.": "Она уже открыта.",
    "Anyway...": "В любом случае...",
    "Bad answer in green dream. (psycho +25)": "Неверный ответ в зелёном сне. (психоз +25)",
    "Hank?": "Хэнк?",
    "{GREEN}One blue{WHITE} for {GREEN}one clip.": "{GREEN}Одна синяя{WHITE} за {GREEN}одну обойму.",
    "Thanks, man.": "Спасибо, приятель.",
    "I appreciate it.": "Я очень ценю это.",
    "Ok...": "Ладно...",
    "You know what?": "А знаешь что?",
    "I don't have any reason to give those to him.": "У меня нет причины отдавать их ему.",
    "I'm not giving this to him without a reason...": "Не стану отдавать это ему без причины...",
    "I need to find someone who needs medicine...": "Нужно найти того, кому нужны лекарства...",
    '"The Director"': '«Режиссёр»',
    '"Acquisitions etc."': '«Закупки и прочее»',
    '"Frequency 102.5."': '«Частота 102,5»',
    "Hello, kitty.": "Привет, киска.",
    "Hey, kitty.": "Эй, киска.",
    "You're such a cute kitty.": "Какая же ты милая кошечка.",
    "I do love you, kitty.": "Я правда тебя люблю, киска.",
    "You're the best, Sleepy Cat.": "Ты лучшая, Сонная Кошка.",
    "How I love you, Sleepy Cat.": "Как же я тебя люблю, Сонная Кошка.",
    "You're so special and precious.": "Ты такая особенная и дорогая.",
    "What a great cat you are, Sleepy Cat.": "Какая же ты замечательная кошка, Сонная Кошка.",
    "Let's see now...": "Так, посмотрим...",
    "It reads...": "Здесь написано...",
    "Wonderful.": "Чудесно.",
    "Ok, let's see...": "Ладно, посмотрим...",
    "I got the {GREEN}bottle of water.": "Я получил {GREEN}бутылку воды.",
    "Ok, let's see what happens...": "Ладно, посмотрим, что будет...",
    "I need to find a proper food to make a combination.": "Нужно найти подходящую еду, чтобы соединить её с этим.",
    "What name describes that?": "Какое имя ему подойдёт?",
    "You're something else...": "Ну ты даёшь...",
    "There's something else which describes you better...": "Есть другое имя, которое подходит тебе лучше...",
    "That's the perfect name for you.": "Это имя тебе идеально подходит.",
    "I've changed my mind...": "Я передумал...",
    "I can think of something better than that.": "Я могу придумать что-нибудь получше.",
    "Ok, here goes...": "Ладно, попробую...",
    "Help me!": "Помогите!",
    "flare": "сигнальная ракета",
    " in here!": " здесь!",
    "move": "двигаться",
    "Hi.": "Привет.",
    "Hey there.": "Привет.",
    "Hi there.": "Привет.",
    "Hi, cat.": "Привет, кошка.",
    "Hi there, little cat.": "Привет, маленькая кошечка.",
    "What's on your mind?": "О чём задумался?",
    "How's it going?": "Как дела?",
    "Hey there, little fella.": "Привет, дружок.",
    "What's going on in your life?": "Что у тебя происходит?",
    "Where did you come from, anyway?": "Откуда ты вообще взялся?",
    "I wonder whose cat you used to be...": "Интересно, чьей кошкой ты был раньше...",
    "You're right.": "Ты прав.",
    "Growing stronger every day!": "С каждым днём становлюсь сильнее!",
    "Man, I know what you mean.": "Чувак, понимаю, о чём ты.",
    "Tell me about it...": "И не говори...",
    "That's right!": "Верно!",
    "I know what you mean...": "Я понимаю, о чём ты...",
    "I feel the same way.": "Я чувствую то же самое.",
    "Full of energy!": "Полон сил!",
    "I like that.": "Мне это нравится.",
    "I'm not much for it either.": "Мне это тоже не очень по душе.",
    "I've been there.": "Я через это проходил.",
    "You're full of beans today!": "Ты сегодня прямо кипишь энергией!",
    "Look at your shiny coat...": "Какая у тебя блестящая шёрстка...",
    "You're so special.": "Ты такая особенная.",
    "Exactly.": "Именно.",
    "The Director's dead...": "Режиссёр мёртв...",
    "I have to go out and end this...": "Я должен выйти и покончить с этим...",
    "I got some kind of {GREEN}diary page{WHITE}.": "Я получил какую-то {GREEN}страницу дневника{WHITE}.",
    "I got the {ORANGE}map of Wing Court, 2F{WHITE}.": "Я получил {ORANGE}карту второго этажа Wing Court{WHITE}.",
    "I got a {GREEN}Sleepy Cat comic{WHITE}.": "Я получил {GREEN}комикс про Сонную Кошку{WHITE}.",
    "Not now...": "Не сейчас...",
    "Chuck, I'm not going to hurt you.": "Чак, я не собираюсь причинять тебе вред.",
    "I'm just gonna BASH YOUR BRAINS IN!": "Я ПРОСТО РАСКРОЮ ТЕБЕ ЧЕРЕП!",
    "Threatened Chuck. (psycho +20)": "Угрожал Чаку. (психоз +20)",
    "Nah, just kidding.": "Да нет, шучу.",
    "I don't have any reason to give that to him.": "У меня нет причины отдавать это ему.",
    "Lovely.": "Прелесть.",
    "Hi!": "Привет!",
    "If you need to see me again,": "Если захочешь увидеться снова,",
    "Y'know?": "Понимаешь?",
    "Let's see if this works...": "Посмотрим, сработает ли...",
    "I'll see you again one day.": "Однажды мы снова увидимся.",
    "My only friend.": "Мой единственный друг.",
    "Pure ground chuck, seasoned at the last second.": "Чистый говяжий фарш, приправленный в последний момент.",
    "Sitting on a bespoke brioche bun, ....": "На особой булочке бриошь...",
    "Sitting on a bespoke brioche bun, ....\x1a": "На особой булочке бриошь...\x1a",
    "... and with my own special 'survivor sauce' to finish.": "... и в завершение — мой особый «соус выжившего».",
    "I can barely contain myself...": "Еле сдерживаюсь...",
    "A medium-rare, aged patty, ...": "Выдержанная котлета средней прожарки, ...",
    "... with deep, juicy marbling, ...": "... с сочными прожилками жира, ...",
    "... lovingly charred and pink inside.": "... заботливо обжаренная, розовая внутри.",
    "... topped with melted American cheese, ...": "... сверху — расплавленный американский сыр, ...",
    "... and dressed with crisp, iceberg lettuce, ...": "... с хрустящим салатом айсберг, ...",
    "... smothered in my special 'survivor sauce.'": "... щедро политая моим особым «соусом выжившего».",
    "The ultimate meal.": "Идеальное блюдо.",
    "A crispy and wholesome spiced tofu patty, ...": "Хрустящая и питательная пряная котлета из тофу, ...",
    "... grilled to perfection.": "... обжаренная до совершенства.",
    "Brought joy to a friend with Sleepy Cat. (sane +50)": "Подарил другу радость с помощью Сонной Кошки. (рассудок +50)",
    "I need to find the right food to combine it with...": "Нужно найти подходящий продукт, чтобы смешать с этим...",
    "No way...": "Ни за что...",
    "This is without doubt the greatest meal I've ever seen.": "Без сомнения, это лучшее блюдо из всех, что я видел.",
    "I'm going to find it hard not to eat this right now...": "Мне будет трудно удержаться и не съесть это прямо сейчас...",
    "This will definitely be one of the best meals...": "Это точно станет одним из лучших блюд...",
    "... I've had since the outbreak began.": "... что я ел с начала эпидемии.",
    "It was as if all my birthdays came at once.": "Будто все мои дни рождения настали разом.",
    "Juicy and pink in the middle, absolutely succulent.": "Сочная и розовая внутри, просто объедение.",
    "I could eat two more.": "Я бы съел ещё две.",
    "I may never even see another burger...": "Может, мне больше никогда не увидеть другого бургера...",
    "Especially one this perfect.": "Особенно такого идеального.",
    "I could eat four more.": "Я бы съел ещё четыре.",
    "And definitely not one this perfect.": "И уж точно не такой идеальный.",
    "Thank you, God of Foods.": "Спасибо тебе, бог еды.",
    "This may be the greatest thing I've ever created.": "Возможно, это лучшее из всего, что я когда-либо готовил.",
    "Firing.": "Выстрел.",
    "Fired a shot. (psycho+1)": "Выстрелил. (психоз +1)",
    "You know, Sleepy, ...": "Знаешь, Соня, ...",
    "Eh, Sleepy?": "Да, Соня?",
    "gas tank": "бензобак",
    "Hey, @catname@.": "Привет, @catname@.",
    "No!": "Нет!",
    "Who are you?": "Кто ты?",
    "Miaow!": "Мяу!",
    "No way!": "Ни за что!",
    "Yeah.": "Ага.",
    "Miaow.": "Мяу.",
    "Mew.": "Мяу.",
    "That's it.": "Вот так.",
    "Oh no...": "О нет...",
    "Well...": "Ну...",
    "This is it.": "Вот оно.",
    "If only...": "Вот бы...",
}


def read(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def main():
    english = {row["key"]: row["text"] for row in read(ENGLISH)}
    rows = read(RUSSIAN)
    repaired = []
    unresolved = []
    for row in rows:
        value = row["text"]
        has_cyrillic = any("\u0400" <= char <= "\u04ff" for char in value)
        if "????" not in value and not (not has_cyrillic and "???" in value):
            continue
        source = english[row["key"]]
        translation = REPAIRS.get(source)
        if translation is None:
            unresolved.append((row["key"], source, row["text"]))
        else:
            row["text"] = translation
            repaired.append(row["key"])
    with RUSSIAN.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["key", "text"], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Repaired {len(repaired)} rows; unresolved damaged rows: {len(unresolved)}")
    for key, source, value in unresolved:
        print(f"{key}\t{source}\t{value}")


if __name__ == "__main__":
    main()
