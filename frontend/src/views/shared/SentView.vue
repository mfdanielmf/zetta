<script setup lang="ts">
import type { ItemMultipleRequest, SharedFileItem, SharedFolderItem } from '@/api/types/types'
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DescargarSeleccionButton from '@/components/multiple/DescargarSeleccionButton.vue'
import Button from '@/components/ui/button/Button.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { TableCell, TableRow } from '@/components/ui/table'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'
import { useGetSentItems } from '@/queries/useItemsQuery'
import { useCancelMultipleShared } from '@/queries/useMultipleQuery'
import {
  downloadFileService,
  formatDateService,
  formatearTamañoService,
} from '@/services/file.services'
import { downloadFolderService } from '@/services/folder.services'
import { useFolderStore } from '@/stores/folder.store'
import { useSelectedStore } from '@/stores/selected.store'
import { elementoItem, referenciaItem } from '@/utils/items'
import { Download, Star, UserRoundX } from 'lucide-vue-next'
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

type ItemEnviado = SharedFileItem | SharedFolderItem

const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

// Un mismo elemento puede estar compartido con varios usuarios: se identifica por id_compartido
function referenciaCompartido(item: ItemEnviado) {
  return { ...referenciaItem(item), id_compartido: item.id }
}

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems()
const { data: dataItems, isLoading: loadingItems } = useGetSentItems(
  pagina,
  limite,
  busquedaDebounced,
)
const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items, referenciaCompartido)
const {
  mutateAsync: mutateCancelarMultiple,
  isPending: pendingCancelarMultiple,
  isSuccess: successCancelarMultiple,
} = useCancelMultipleShared()
const { toggleFavorite, favoriteState } = useToggleFavoriteMultiple()

const noData = computed(() => !dataItems.value || dataItems.value.total < 1)

function handleNavigationDetallesCarpeta(item: ItemEnviado) {
  if (item.tipo === 'file') return

  folderStore.setCarpetaActiva(item.carpeta.id, item.carpeta.nombre_original)

  router.push({ name: 'carpetaCompartida', params: { id: item.carpeta.id } })
}

async function descargarElemento(item: ItemEnviado) {
  if (item.tipo === 'file') {
    await downloadFileService(item.archivo.id, item.archivo.nombre_original)
  } else {
    await downloadFolderService(item.carpeta.id, item.carpeta.nombre_original)
  }
}

async function cancelarCompartido(item: ItemEnviado) {
  try {
    const data: ItemMultipleRequest = [referenciaCompartido(item)]

    await mutateCancelarMultiple(data)
  } catch {}
}

async function cancelarCompartidoSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await mutateCancelarMultiple(selectedStore.itemsSeleccionados)

      if (successCancelarMultiple.value) selectedStore.reset()
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex items-center flex-wrap justify-between gap-4">
      <ItemsBuscador
        v-model="busqueda"
        class="max-w-73.5"
        :cargando="loadingItems"
        :total="dataItems?.total ?? 0"
      />

      <div class="space-x-4" v-if="selectedStore.hayItems">
        <DescargarSeleccionButton />

        <Button
          variant="outline"
          class="cursor-pointer"
          @click="cancelarCompartidoSeleccion"
          :disabled="pendingCancelarMultiple"
        >
          <Spinner v-if="pendingCancelarMultiple" />
          <UserRoundX v-else />
          {{ pendingCancelarMultiple ? 'Cancelando...' : 'Cancelar compartido' }}
        </Button>
      </div>
    </div>

    <ItemsTabla
      :columnas="[
        'Nombre',
        'Propietario',
        'Compartido Con',
        'Tamaño',
        'Fecha Compartido',
        'Acciones',
      ]"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Los archivos y carpetas que compartas se mostrarán aquí."
      :todos-seleccionados="todosSeleccionados"
      @seleccionar-todos="seleccionarTodos"
    >
      <TableRow
        v-for="item in dataItems?.items"
        :key="item.id"
        @click="handleNavigationDetallesCarpeta(item)"
        :class="{ 'hover:cursor-pointer': item.tipo === 'folder' }"
      >
        <TableCell class="cursor-default" @click.stop>
          <div class="flex items-center gap-4">
            <Checkbox
              class="border-neutral-400"
              :model-value="estaSeleccionado(item)"
              @update:model-value="toggleSeleccion(item)"
            />

            <Star
              @click.stop="toggleFavorite(item)"
              :size="20"
              :fill="favoriteState(item) ? 'black' : 'transparent'"
            />
          </div>
        </TableCell>

        <TableCell class="font-medium">
          <ItemNombre :nombre="elementoItem(item).nombre_original" :tipo="item.tipo" />
        </TableCell>

        <TableCell class="font-medium">
          {{ item.propietario.nombre }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.receptor.nombre }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.tipo === 'file' ? formatearTamañoService(item.archivo.tamaño_bytes) : '-' }}
        </TableCell>

        <TableCell class="font-medium">
          {{ formatDateService(item.fecha_compartido) }}
        </TableCell>
        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem class="cursor-pointer" @click="descargarElemento(item)">
              <Download />
              Descargar
            </DropdownMenuItem>

            <DropdownMenuItem class="cursor-pointer" @click="cancelarCompartido(item)">
              <UserRoundX />
              Cancelar compartido
            </DropdownMenuItem>
          </ItemAcciones>
        </TableCell>
      </TableRow>
    </ItemsTabla>
  </div>

  <ItemsPaginacion
    v-model="pagina"
    :total="dataItems?.total ?? 0"
    :limite="dataItems?.limite ?? limite"
  />
</template>
