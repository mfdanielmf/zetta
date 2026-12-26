import type {
  GetFavoriteItemsResponse,
  GetItemsResponse,
  GetReceivedItemsResponse,
  ItemMultipleRequest,
} from '@/api/types/types'
import { obtenerFavoritosService } from '@/services/favorite.services'
import { toggleFavoriteMultipleService } from '@/services/multiple.services'
import { useAuthStore } from '@/stores/auth.store'
import { useMutation, useMutationState, useQuery, useQueryClient } from '@tanstack/vue-query'
import axios from 'axios'
import { computed, type Ref } from 'vue'
import { toast } from 'vue-sonner'

type FavoriteItem =
  | GetItemsResponse['items'][number]
  | GetReceivedItemsResponse['items'][number]
  | GetFavoriteItemsResponse['items'][number]

type FavoriteChange = ItemMultipleRequest[number] & { userId: string; favorito: boolean }

export function useGetFavoriteItems(
  pagina: Ref<number>,
  limite: number = 25,
  busqueda: Ref<string>,
) {
  const authStore = useAuthStore()
  const pendingFavorite = usePendingFavoriteChange()
  const query = useQuery({
    queryKey: ['favoritos', authStore.usuario?.id, pagina, busqueda],
    queryFn: () => obtenerFavoritosService(pagina.value, limite, busqueda.value),
    enabled: computed(() => !!authStore.usuario?.id),
  })

  const data = computed(() => {
    const page = query.data.value
    if (!page) return page

    const items = page.items.filter((item) => pendingFavorite(item) !== false)
    return items.length === page.items.length ? page : { ...page, items }
  })

  return { ...query, data }
}

function itemReference(item: FavoriteItem): ItemMultipleRequest[number] {
  if (item.tipo === 'file') {
    return { id: 'archivo' in item ? item.archivo.id : item.id, tipo: 'archivo' }
  }

  return { id: 'carpeta' in item ? item.carpeta.id : item.id, tipo: 'carpeta' }
}

function usePendingFavoriteChange() {
  const authStore = useAuthStore()
  const pending = useMutationState({
    filters: { mutationKey: ['toggleFavorite'], exact: true, status: 'pending' },
    select: (mutation) => mutation.state.variables as FavoriteChange,
  })

  return (item: FavoriteItem) => {
    const { id, tipo } = itemReference(item)

    return pending.value.find(
      (change) =>
        change.userId === authStore.usuario?.id && change.id === id && change.tipo === tipo,
    )?.favorito
  }
}

export function useToggleFavoriteMultiple() {
  const authStore = useAuthStore()
  const queryClient = useQueryClient()
  const pendingFavorite = usePendingFavoriteChange()

  const { mutate } = useMutation({
    mutationKey: ['toggleFavorite'],
    mutationFn: async ({ id, tipo }: FavoriteChange) => {
      const result = await toggleFavoriteMultipleService([{ id, tipo }])
      if (result.errores?.total_errores) {
        throw new Error('Error al actualizar el estado favorito')
      }
    },
    retry: false,
    onSuccess: () => {
      toast.success('Favorito actualizado')
    },
    onError: (e: unknown) => {
      if (axios.isAxiosError(e)) {
        toast.error(e.response?.data?.detail || 'Error al actualizar el estado favorito')
      } else {
        toast.error('Error al actualizar el estado favorito')
      }
    },
    onSettled: (_, error, { userId }) => {
      const refresh = Promise.all([
        queryClient.invalidateQueries({ queryKey: ['items', userId] }),
        queryClient.invalidateQueries({ queryKey: ['favoritos', userId] }),
        queryClient.invalidateQueries({ queryKey: ['itemsCarpeta', userId] }),
        queryClient.invalidateQueries({ queryKey: ['itemsCompartidos', userId] }),
        queryClient.invalidateQueries({ queryKey: ['itemsRecibidos', userId] }),
      ])

      // Devolver estado anterior si falla la petición
      if (!error) return refresh
    },
  })

  function favoriteState(item: FavoriteItem) {
    return pendingFavorite(item) ?? ('favorito' in item ? item.favorito : true)
  }

  function isFavoritePending(item: FavoriteItem) {
    return pendingFavorite(item) !== undefined
  }

  function toggleFavorite(item: FavoriteItem) {
    const userId = authStore.usuario?.id
    if (!userId || isFavoritePending(item)) return

    mutate({ ...itemReference(item), userId, favorito: !favoriteState(item) })
  }

  return { toggleFavorite, favoriteState }
}
