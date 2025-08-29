from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import BIGINT
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

class User(Base):
    '''Модель пользователя бота'''
    __tablename__ = 'user'

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BIGINT, unique=True, nullable=False)
    user_name = Column(String)
    first_name = Column(String)    
    last_name = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user_word = relationship('UserWords', back_populates='user')

class UserWords(Base):
    '''Добавленные пользователем слова'''
    __tablename__ = 'user_words'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BIGINT, ForeignKey('user.telegram_id'), nullable=False)
    word_en = Column(String, nullable=False)
    word_ru = Column(String, nullable=False)
    added_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship('User', back_populates='user_word')

class Dictionary(Base):
    '''Общий набор слов'''
    __tablename__ = 'dictionary'

    id = Column(Integer, primary_key=True, autoincrement=True)
    word_en = Column(String, unique=True, nullable=False)
    word_ru = Column(String, nullable=False)