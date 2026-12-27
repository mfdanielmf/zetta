import config from '@/config/config'
import { useSelectedStore } from '@/stores/selected.store'
import { useDebounceFn } from '@vueuse/core'
import { ref, watch, type WatchSource } from 'vue'

// Estado de paginación y búsqueda compartido por las vistas de tabla
export function useListadoItems(idCarpeta?: WatchSource<string>) {
  const selectedStore = useSelectedStore()

  const pagina = ref<number>(1)
  const limite = config.LIMITE_FETCH
  const busqueda = ref<string>('')
  const busquedaDebounced = ref<string>('')

  const setBusquedaDebounced = useDebounceFn((valor: string) => {
    if (busquedaDebounced.value === valor) return

    busquedaDebounced.value = valor
    pagina.value = 1
  }, 500)

  watch(busqueda, (valor: string) => {
    setBusquedaDebounced(valor)
    selectedStore.reset()
  })

  watch(pagina, () => {
    selectedStore.reset()
  })

  if (idCarpeta) {
    watch(idCarpeta, () => {
      pagina.value = 1
      busqueda.value = ''
      busquedaDebounced.value = ''
      selectedStore.reset()
    })
  }

  return { pagina, limite, busqueda, busquedaDebounced }
}
