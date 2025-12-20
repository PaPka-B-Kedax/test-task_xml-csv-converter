import re
import csv
import logging
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from argparse import Namespace
from collections import Counter
from datetime import datetime


def parser_arguments() -> Namespace:
    parser = argparse.ArgumentParser(description="Путь к xml")
    parser.add_argument("path", type=str, help="Путь к xml файлу")

    return parser.parse_args()


def setup_dir(file_path: Path) -> tuple:
    base_dir = file_path.parent
    log_dir = base_dir / "log"
    log_dir.mkdir(exist_ok=True)
    arh_dir = base_dir / "arh"
    arh_dir.mkdir(exist_ok=True)
    bad_dir = base_dir / "bad"
    bad_dir.mkdir(exist_ok=True)

    return log_dir, arh_dir, bad_dir


def setup_logging(log_file: str):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
        filename=log_file,
        filemode="w",
    )


def get_encoding(file_path: Path) -> str:
    try:
        with open(file_path, "rb") as f:
            text = f.readline()
            match = re.search(b'encoding=["\'](.*?)["\']', text)
            if match:
                return match.group(1).decode("utf-8")
    except Exception as e:
        logging.error(f"Не удалось определить кодировку. Используем utf-8. Ошибка: {e}")

    return "utf-8"


def open_xml(file_path: Path) -> tuple:
    try:
        tree = ET.parse(file_path)
    except FileNotFoundError as e:
        logging.error(f"Ошибка: файл не найден {e}")
        return [], False
    except ET.ParseError as e:
        logging.error(f"Ошибка структуры XML: {e}")
        return [], False
    except Exception as e:
        logging.error(f"Ошибка при открытии файла: {e}")
        return [], False
    
    root = tree.getroot()

    try:
        date_tag = root.find("СлЧаст/ОбщСвСч/ИдФайл/ДатаФайл").text
        if date_tag:
            datetime.strptime(date_tag, "%d.%m.%Y")
    except Exception as e:
        logging.error(f"Ошибка: Проблема с датой актуальности данных {e}")
        return [], False
    
    all_payer = []
    payer_list = root.findall("ИнфЧаст/Плательщик")
    
    for i, payer in enumerate(payer_list, start=1):
        try:
            account_tag = payer.find("ЛицСч")
            if account_tag is None or not account_tag.text:
                logging.warning(f"Строка номер {i} не имеет одного из ключевых реквизитов(ЛицСЧ). Пропускаем.")
                continue
            else:
                account = account_tag.text

            fio_tag = payer.find("ФИО")
            if fio_tag is None or not fio_tag.text:
                logging.warning(f"Строка номер {i} не имеет одного из ключевых реквизитов(ФИО). Пропускаем.")
                continue
            else:
                fio = fio_tag.text
            
            period_tag = payer.find("Период")
            if period_tag is None or not period_tag.text:
                logging.warning(f"Строка номер {i} не имеет одного из ключевых реквизитов(Период). Пропускаем.")
                continue
            else:
                period = period_tag.text

            address_tag = payer.find("Адрес")
            address = (address_tag.text or "") if address_tag is not None else ""

            amount_tag = payer.find("Сумма")
            amount = (amount_tag.text or "") if amount_tag is not None else ""
            
            payer_one = {
                "filename": file_path.name,
                "date": date_tag,
                "account": account,
                "fio": fio,
                "address": address,
                "period": period,
                "amount": amount                
                }
            all_payer.append(payer_one)
        except AttributeError:
            logging.warning(f"Строка номер {i} не имеет одного из ключевых реквизитов. Пропускаем.")
            continue

    return all_payer, True


def check_dup(payers: list) -> set:
    check = []
    blacklist = set()
    for payer in payers:
        check.append(f"{payer['account']}_{payer['period']}")
    duplicates = Counter(check)
    for key, value in duplicates.items():
        if value > 1:
            blacklist.add(key)
    return blacklist


def filtering(data_payer: list, blacklist: set) -> list:
    filtereds = []
    for payer in data_payer:
        key = f"{payer['account']}_{payer['period']}"
        if key in blacklist:
            logging.warning(f"Дубликат! Лицсч: {payer['account']}, Период: {payer['period']}. Пропускаем.")
            continue

        period = payer['period']
        if len(period) != 6 or not period.isdigit():
            logging.warning(f"Неправильный период! Лицсч: {payer['account']}, Период: {payer['period']}. Пропускаем.")
            continue
        else:
            try:
                datetime.strptime(period, "%m%Y")
            except ValueError:
                logging.warning(f"Неправильный период! Лицсч: {payer['account']}, Период: {payer['period']}. Пропускаем.")
                continue

        amount = payer['amount']
        if amount:
            try:
                amount_fl = float(amount)
                if amount_fl <= 0:
                    logging.warning(f"Неправильная сумма! Лицсч: {payer['account']}, Период: {payer['period']}. Пропускаем.")
                    continue
                payer['amount'] = f"{amount_fl:.2f}"
            except ValueError:
                logging.warning(f"Неправильная сумма! Лицсч: {payer['account']}, Период: {payer['period']}. Пропускаем.")
                continue

        filtereds.append(payer)
    return filtereds


def save_csv(data, file_path, encoding):
    csv_path = file_path.with_suffix(".csv")
    try:
        with open(csv_path, "w", newline="", encoding=encoding) as f:
            writer = csv.writer(f, delimiter=";")
            for row in data:
                writer.writerow([
                    row["filename"],
                    row["date"],
                    row["account"],
                    row["fio"],
                    row["address"],
                    row["period"],
                    row["amount"]
                ])
        logging.info(f"csv файл успешно создан: {csv_path}")
        return True
    except Exception as e:
        logging.error(f"Ошибка при записи csv: {e}")
        if csv_path.exists():
            csv_path.unlink()
        return False


def main(path: Path):
    file_path = Path(path)
    if not file_path.exists() or not file_path.is_file():
        print("Ошибка: файл несуществует или это папка!")
        return

    log_dir, arh_dir, bad_dir = setup_dir(file_path)
    if not log_dir:
        print("Ошибка: не удалось создать папку для log!")
        return
    log_file = log_dir / f"{file_path.name}.log"
    setup_logging(log_file)

    logging.info(f"Начало обработки файла: {file_path.name}.")
    logging.info(f"Получаем кодировку файла.")
    encoding = get_encoding(file_path)
    if not encoding:
        logging.error("Ошибка: не удалось получить кодировку!")
        return
    logging.info(f"Кодировка получена: {encoding}")

    logging.info("Открываю xml файл.")
    data_payer, success = open_xml(file_path)
    if not success:
        logging.error("Ошибка: не удалось прочитать файл! Файл перемещён в bad.")
        try:
            file_path.replace(bad_dir / file_path.name)
        except OSError as e:
            logging.error(f"Ошибка: Не удалось переместить файл в bad {e}")
        return
    if not data_payer:
        logging.warning("Файл целый, но не содержит записей о плательщиках.")
    logging.info("Данные получены.")

    logging.info("Фильтрую данные.")
    blacklist = check_dup(data_payer)
    filtereds = filtering(data_payer, blacklist)
    logging.info("Фильтрация прошла успешно.")

    logging.info("Сохраняю в csv файл.")
    csv = save_csv(filtereds, file_path, encoding)
    if csv:
        try:
            file_path.replace(arh_dir / file_path.name)
            logging.info("Файл обработан и перемещён в папку arh.")
        except OSError as e:
            logging.error(f"Ошибка: Не удалось переместить файл в arh {e}")
    else:
        try:
            file_path.replace(bad_dir / file_path.name)
            logging.error("Ошибка записи csv. Файл перемещён в bad.")
        except OSError as e:
            logging.error(f"Ошибка: Не удалось переместить файл в bad {e}")
    
    logging.info("Конец обработки файла")

if __name__ == "__main__":
    args: Namespace = parser_arguments()
    main(path=args.path)