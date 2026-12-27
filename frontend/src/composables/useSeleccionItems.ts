import { useSelectedStore } from '@/stores/selected.store'
import { referenciaItem, type ItemListado, type ReferenciaItem } from '@/utils/items'
import { computed, toValue, type MaybeRefOrGetter } from 'vue'

// Selección múltiple de los items de la página actual
export function useSeleccionItems<T extends ItemListado>(
  items: MaybeRefOrGetter<T[] | undefined>,
  referencia: (item: T) => ReferenciaItem = referenciaItem,
) {
  const selectedStore = useSelectedStore()

  const todosSeleccionados = computed(() => {
    const lista = toValue(items)

    return !!lista?.length && lista.every((item) => estaSeleccionado(item))
  })

  function seleccionarTodos(checked: boolean | 'indeterminate') {
    const lista = toValue(items)

    if (checked && lista) {
      selectedStore.seleccionarTodos(lista.map((item) => referencia(item)))
    } else {
      selectedStore.reset()
    }
  }

  function estaSeleccionado(item: T) {
    const { id, id_compartido } = referencia(item)

    return selectedStore.estaSeleccionado(id, id_compartido ?? undefined)
  }

  function toggleSeleccion(item: T) {
    const { id, tipo, id_compartido } = referencia(item)

    selectedStore.toggleSeleccionado(
      id,
      tipo === 'archivo' ? 'file' : 'folder',
      id_compartido ?? undefined,
    )
  }

  return { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion }
}
