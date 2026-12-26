from sqlalchemy.orm import Query


def paginar_consultas(
    primera: Query, segunda: Query, offset: int, limite: int
) -> tuple[int, list]:
    # Obtenemos la cantidad de resultados de cada query
    total_primera: int = primera.order_by(None).count()
    total_segunda: int = segunda.order_by(None).count()

    items = []

    # Si el offset es 10 por ejemplo y el total de primera (carpetas) es 20, tenemos margen para llenar con carpetas hasta el límite
    # y si por ejemplo es 21, ya no entran todas las carpetas, por lo que tenemos que llenar con archivos
    if offset < total_primera:
        items.extend(primera.offset(offset).limit(limite).all())

    # Si por ejemplo el limite es 50, tenemos 30 carpetas, tenemos que llenar el resto con archivos
    restantes = limite - len(items)

    if restantes > 0 and total_segunda > 0:
        items.extend(
            segunda.offset(max(0, offset - total_primera)).limit(restantes).all()
        )

    items_totales = total_primera + total_segunda

    return items_totales, items
