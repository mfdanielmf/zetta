import type {
  GetFavoriteItemsResponse,
  GetItemsResponse,
  GetReceivedItemsResponse,
  ItemMultipleRequest,
} from '@/api/types/types'

type ItemPlano = GetItemsResponse['items'][number]
type ItemAnidado =
  | GetReceivedItemsResponse['items'][number]
  | GetFavoriteItemsResponse['items'][number]

export type ItemListado = ItemPlano | ItemAnidado
export type ReferenciaItem = ItemMultipleRequest[number]

// Referencia { id, tipo } que espera el backend en las operaciones múltiples
export function referenciaItem(item: ItemListado): ReferenciaItem {
  if (item.tipo === 'file') {
    return { id: 'archivo' in item ? item.archivo.id : item.id, tipo: 'archivo' }
  }

  return { id: 'carpeta' in item ? item.carpeta.id : item.id, tipo: 'carpeta' }
}

// Archivo o carpeta contenido en los items de favoritos y compartidos
export function elementoItem<T extends ItemAnidado>(item: T) {
  return item.tipo === 'file' ? item.archivo : item.carpeta
}
