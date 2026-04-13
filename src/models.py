from pydantic import BaseModel, Field
from typing import Optional, List


class PositionItem(BaseModel):
    number: Optional[str] = None
    name: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[str] = None
    price_without_vat: Optional[str] = None
    amount_without_vat: Optional[str] = None
    nmc_per_unit: Optional[str] = None  # НМЦ за единицу


class TenderData(BaseModel):
    # Реквизиты поставщика
    full_name: Optional[str] = None           # Полное наименование
    short_name: Optional[str] = None          # Краткое наименование
    inn: Optional[str] = None
    kpp: Optional[str] = None
    ogrn: Optional[str] = None
    legal_address: Optional[str] = None
    postal_address: Optional[str] = None

    # Банковские реквизиты
    bank_name: Optional[str] = None
    checking_account: Optional[str] = None
    correspondent_account: Optional[str] = None
    bik: Optional[str] = None

    # Контакты и подписант
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    signatory_name: Optional[str] = None
    signatory_position: Optional[str] = None

    # Данные закупки (от заказчика)
    purchase_subject: Optional[str] = None    # Предмет закупки
    customer_name: Optional[str] = None       # Заказчик
    purchase_number: Optional[str] = None
    lot: Optional[str] = None
    lot_code: Optional[str] = None
    deadline_date: Optional[str] = None       # Срок подачи предложений

    # Условия
    currency: Optional[str] = None
    vat_rate: Optional[str] = None
    offer_validity_days: Optional[str] = None
    payment_terms: Optional[str] = None
    delivery_deadline: Optional[str] = None
    warranty_period: Optional[str] = None
    delivery_address: Optional[str] = None

    # Номенклатура (Field with default_factory to make mutable default explicit)
    positions: List[PositionItem] = Field(default_factory=list)

    # Итоги
    total_without_vat: Optional[str] = None
    vat_amount: Optional[str] = None
    total_with_vat: Optional[str] = None

    # Для заявки
    application_date: Optional[str] = None
    outgoing_number: Optional[str] = None
