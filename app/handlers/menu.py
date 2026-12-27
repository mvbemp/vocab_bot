"""Pastdagi asosiy menyu tugmalari.

Bu router birinchi ulanadi: menyu tugmasi har qanday holatda (masalan, so'z
qo'shish o'rtasida) ham ishlaydi va boshlangan jarayonni bekor qiladi.
"""
from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from .. import texts as T
from ..db import DB
from . import add, misc, session, start

router = Router()


@router.message(F.text == T.MENU_START)
async def m_start(message: Message, bot: Bot, db: DB, state: FSMContext):
    await state.clear()
    await session.start_session(bot, db, message.from_user.id, "today")


@router.message(F.text == T.MENU_STATS)
async def m_stats(message: Message, db: DB, state: FSMContext):
    await state.clear()
    await misc.cmd_stats(message, db)


@router.message(F.text == T.MENU_ADD)
async def m_add(message: Message, db: DB, state: FSMContext):
    await state.clear()
    await add.cmd_add(message, db, state)


@router.message(F.text == T.MENU_SETTINGS)
async def m_settings(message: Message, db: DB, state: FSMContext):
    await start.cmd_settings(message, db, state)


@router.message(F.text == T.MENU_HELP)
async def m_help(message: Message, db: DB, state: FSMContext):
    await state.clear()
    await misc.cmd_help(message, db)
