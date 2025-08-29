from models import Base, Dictionary
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import DSN
import xml.etree.ElementTree as ET
import os

XML_FILE = os.path.join(os.path.dirname(__file__), 'dictionary.xml')

# Функция загрузки слов в словарь
def load_dictionary():
    tree = ET.parse(XML_FILE)
    root = tree.getroot()
    dictionary = {}
    for entry in root.findall('entry'):
        en = entry.find('en').text.strip().lower()
        ru = entry.find('ru').text.strip().lower()
        dictionary[en] = ru
    return dictionary

def create_session():
    engine = create_engine(DSN)
    Session = sessionmaker(bind=engine)
    return engine, Session

def create_database():
    engine, Session = create_session()
    try:
        print('Создание таблиц в базе данных...')
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        print('✅ Таблицы успешно созданы!')

        # Загрузка слов в базу данных
        with Session() as session:
            dictionary = load_dictionary()
            for en, ru in dictionary.items():
                session.add(Dictionary(word_en=en, word_ru=ru))
            print('✅ Таблица "dictionary" заполнена данными')
            session.commit()
        return True
    
    except Exception as e:
        print(f'❌ Ошибка при создании таблиц: {e}')
        return False


if __name__ == '__main__':
    create_database()