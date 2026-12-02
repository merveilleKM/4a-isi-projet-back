from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session, select, col

from app.database import get_session
from app.models import Menu, MenuProduct, OrderItem, Product
from app.schemas import MenuCreate, MenuProductIn, MenuRead, MenuProductRead, MenuUpdate

router = APIRouter(prefix="/menus", tags=["menus"])


def build_menu_read(session: Session, menu: Menu) -> MenuRead:
    """Assemble un menu avec le détail de ses produits."""
    rows = session.exec(
        select(MenuProduct, Product)
        .where(MenuProduct.menu_id == menu.id)
        .where(MenuProduct.product_id == Product.id)
    ).all()
    return MenuRead(
        id=menu.id,
        name=menu.name,
        price=menu.price,
        available_from=menu.available_from,
        available_to=menu.available_to,
        products=[
            MenuProductRead(
                product_id=p.id,
                name=p.name,
                price=p.price,
                quantity=mp.quantity
            )
            for mp, p in rows
        ],
    )


def check_products_exist(session: Session, items: list[MenuProductIn]):
    """Vérifie que tous les produits existent."""
    ids = {i.product_id for i in items}
    found = set(session.exec(select(Product.id).where(col(Product.id).in_(ids))).all())
    missing = ids - found
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"Produit(s) introuvable(s) : {sorted(missing)}"
        )


def set_menu_products(session: Session, menu_id: int, items: list[MenuProductIn]):
    """Remplace la composition d'un menu (sans commit)."""
    # Supprime les anciennes associations
    for old in session.exec(select(MenuProduct).where(MenuProduct.menu_id == menu_id)).all():
        session.delete(old)
    session.flush()

    # Ajoute les nouvelles
    for item in items:
        session.add(
            MenuProduct(
                menu_id=menu_id,
                product_id=item.product_id,
                quantity=item.quantity
            )
        )


@router.get("/", response_model=list[MenuRead], summary="Lister les menus")
def list_menus(session: Session = Depends(get_session)):
    """Retourne tous les menus (version simplifiée sans filtre de date)."""
    menus = session.exec(select(Menu)).all()
    return [build_menu_read(session, m) for m in menus]


@router.get("/{menu_id}", response_model=MenuRead, summary="Détail d'un menu")
def get_menu(menu_id: int, session: Session = Depends(get_session)):
    menu = session.get(Menu, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="Menu introuvable")
    return build_menu_read(session, menu)


@router.post("/", response_model=MenuRead, status_code=201, summary="Créer un menu")
def create_menu(
    data: MenuCreate,
    session: Session = Depends(get_session),
):
    check_products_exist(session, data.products)

    menu = Menu(
        name=data.name,
        price=data.price,
        available_from=data.available_from,
        available_to=data.available_to,
    )
    session.add(menu)
    session.flush()  # pour obtenir menu.id

    set_menu_products(session, menu.id, data.products)

    session.commit()
    session.refresh(menu)
    return build_menu_read(session, menu)


@router.patch("/{menu_id}", response_model=MenuRead, summary="Modifier un menu")
def update_menu(
    menu_id: int,
    data: MenuUpdate,
    session: Session = Depends(get_session),
):
    menu = session.get(Menu, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="Menu introuvable")

    # Mise à jour des champs simples
    fields = data.model_dump(exclude_unset=True)
    fields.pop("products", None)  # on gère les produits à part
    menu.sqlmodel_update(fields)

    # Mise à jour de la composition si fournie
    if data.products is not None:
        check_products_exist(session, data.products)
        set_menu_products(session, menu.id, data.products)

    session.add(menu)
    session.commit()
    session.refresh(menu)
    return build_menu_read(session, menu)


@router.delete("/{menu_id}", status_code=204, summary="Supprimer un menu")
def delete_menu(
    menu_id: int,
    session: Session = Depends(get_session),
):
    menu = session.get(Menu, menu_id)
    if menu is None:
        raise HTTPException(status_code=404, detail="Menu introuvable")

    # Empêche la suppression si le menu est déjà dans des commandes
    used = session.exec(
        select(OrderItem).where(OrderItem.menu_id == menu_id)
    ).first()
    if used:
        raise HTTPException(
            status_code=409,
            detail="Menu présent dans des commandes : suppression impossible"
        )

    # Supprime d'abord les associations MenuProduct
    for mp in session.exec(select(MenuProduct).where(MenuProduct.menu_id == menu_id)).all():
        session.delete(mp)

    session.delete(menu)
    session.commit()
    return Response(status_code=204)