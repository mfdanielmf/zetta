import itemsApi from '@/api/items/items.api'
import type { GetItemsResponse } from '@/api/types/types'
import { useAuthStore } from '@/stores/auth.store'
import { useSelectedStore } from '@/stores/selected.store'
import { useMutation, useMutationState, useQueryClient } from '@tanstack/vue-query'
import axios from 'axios'
import { computed, ref, type Ref } from 'vue'
import { toast } from 'vue-sonner'

type Item = GetItemsResponse['items'][number]

interface Movimiento {
  item: Item
  idDestino: string | null
  idUsuario: string
  deshacer?: boolean
}

const mutationKey = ['moverItem']

export function useArrastrarItem(lista: Ref<GetItemsResponse | undefined>) {
  const authStore = useAuthStore()
  const selectedStore = useSelectedStore()
  const queryClient = useQueryClient()
  const arrastrado = ref<Item>()
  const destinoActivo = ref<string | null>()
  const cursor = ref({ x: 0, y: 0 })
  const pendientes = useMutationState({
    filters: { mutationKey, status: 'pending' },
    select: (mutation) => mutation.state.variables as Movimiento,
  })

  const { mutate, isPending } = useMutation({
    mutationKey,
    mutationFn: ({ item, idDestino, idUsuario }: Movimiento) => {
      toast.dismiss(`mover-${idUsuario}-${item.id}`)

      return itemsApi.moverItem(item.id, {
        id_carpeta_destino: idDestino,
        tipo: item.tipo === 'file' ? 'archivo' : 'carpeta',
      })
    },
    onSuccess: (_, { item, idUsuario }) => {
      if (authStore.usuario?.id === idUsuario && selectedStore.estaSeleccionado(item.id)) {
        selectedStore.toggleSeleccionado(item.id, item.tipo)
      }
    },
    onError: (error) => {
      const detalle = axios.isAxiosError(error) ? error.response?.data?.detail : undefined

      toast.error(typeof detalle === 'string' ? detalle : 'No se pudo mover el elemento')
    },
    onSettled: async (_, error, { item, idDestino, idUsuario, deshacer }) => {
      const origen = item.id_carpeta
        ? ['itemsCarpeta', idUsuario, item.id_carpeta]
        : ['items', idUsuario]

      const destino = idDestino ? ['itemsCarpeta', idUsuario, idDestino] : ['items', idUsuario]

      const actualizacion = Promise.all([
        queryClient.invalidateQueries({ queryKey: origen }),
        queryClient.invalidateQueries({ queryKey: destino }),
        queryClient.invalidateQueries({ queryKey: ['favoritos'] }),
      ])

      if (error) return

      await actualizacion
      if (authStore.usuario?.id !== idUsuario) return

      if (deshacer) {
        toast.success('Movimiento deshecho')
        return
      }

      toast.success('Elemento movido', {
        id: `mover-${idUsuario}-${item.id}`,
        action: {
          label: 'Deshacer',
          onClick: () => {
            if (authStore.usuario?.id !== idUsuario) return
            mutate({
              item: { ...item, id_carpeta: idDestino },
              idDestino: item.id_carpeta ?? null,
              idUsuario,
              deshacer: true,
            })
          },
        },
      })
    },
  })

  const ocupado = computed(() => isPending.value || pendientes.value.length > 0)

  const dataItems = computed(() => {
    const datos = lista.value
    if (!datos || !pendientes.value.length) return datos

    const items = datos.items.filter(
      (item) =>
        !pendientes.value.some(
          (movimiento) =>
            movimiento.idUsuario === authStore.usuario?.id &&
            movimiento.item.id === item.id &&
            (movimiento.item.id_carpeta ?? null) === (item.id_carpeta ?? null),
        ),
    )
    return { ...datos, items, total: datos.total - (datos.items.length - items.length) }
  })

  function puedeArrastrar(item: Item) {
    return !ocupado.value && item.id_usuario === authStore.usuario?.id
  }

  function iniciarArrastre(evento: DragEvent, item: Item) {
    if (!puedeArrastrar(item) || !evento.dataTransfer) {
      evento.preventDefault()
      return
    }

    arrastrado.value = item
    evento.dataTransfer.effectAllowed = 'move'
    evento.dataTransfer.setData('text/plain', item.id)
  }

  function terminarArrastre() {
    arrastrado.value = undefined
    destinoActivo.value = undefined
  }

  function esDestinoValido(item: Item) {
    return (
      arrastrado.value &&
      puedeArrastrar(item) &&
      item.tipo === 'folder' &&
      arrastrado.value.id !== item.id
    )
  }

  function sobreCarpeta(evento: DragEvent, item: Item) {
    if (!esDestinoValido(item)) return

    permitirSoltar(evento, item.id)
  }

  function permitirSoltar(evento: DragEvent, idDestino: string | null) {
    if (!arrastrado.value || ocupado.value) return

    evento.preventDefault()
    destinoActivo.value = idDestino
    cursor.value = { x: evento.clientX, y: evento.clientY }
    if (evento.dataTransfer) evento.dataTransfer.dropEffect = 'move'
  }

  function salirDelDestino(evento: DragEvent, idDestino: string | null) {
    if (destinoActivo.value !== idDestino) return
    if (
      evento.currentTarget instanceof Node &&
      evento.relatedTarget instanceof Node &&
      evento.currentTarget.contains(evento.relatedTarget)
    )
      return

    destinoActivo.value = undefined
  }

  function soltarEnCarpeta(evento: DragEvent, destino: Item) {
    if (esDestinoValido(destino)) soltarEnDestino(evento, destino.id)
  }

  function soltarEnDestino(evento: DragEvent, idDestino: string | null) {
    const item = arrastrado.value
    const idUsuario = authStore.usuario?.id
    if (!item || !idUsuario || ocupado.value || (item.id_carpeta ?? null) === idDestino) return

    evento.preventDefault()
    terminarArrastre()
    mutate({ item, idDestino, idUsuario })
  }

  return {
    dataItems,
    arrastrado,
    permitirSoltar,
    soltarEnDestino,
    destinoActivo,
    cursor,
    salirDelDestino,
    puedeArrastrar,
    iniciarArrastre,
    terminarArrastre,
    sobreCarpeta,
    soltarEnCarpeta,
  }
}
