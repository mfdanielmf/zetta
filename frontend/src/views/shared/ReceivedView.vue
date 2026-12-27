<script setup lang="ts">
import type { SharedFileItem, SharedFolderItem } from '@/api/types/types'
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DescargarSeleccionButton from '@/components/multiple/DescargarSeleccionButton.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import { TableCell, TableRow } from '@/components/ui/table'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useToggleFavoriteMultiple } from '@/queries/useFavoritesQuery'
import { useGetReceivedItems } from '@/queries/useItemsQuery'
import {
  downloadFileService,
  formatDateService,
  formatearTamañoService,
} from '@/services/file.services'
import { downloadFolderService } from '@/services/folder.services'
import { useFolderStore } from '@/stores/folder.store'
import { useSelectedStore } from '@/stores/selected.store'
import { elementoItem } from '@/utils/items'
import { Download, Star } from 'lucide-vue-next'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems()
const { data: dataItems, isLoading: loadingItems } = useGetReceivedItems(
  pagina,
  limite,
  busquedaDebounced,
)
const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items)
const { toggleFavorite, favoriteState } = useToggleFavoriteMultiple()

const noData = computed(() => !dataItems.value || dataItems.value.total < 1)

function handleNavigationDetallesCarpeta(item: SharedFileItem | SharedFolderItem) {
  if (item.tipo === 'file') return

  folderStore.setCarpetaActiva(item.carpeta.id, item.carpeta.nombre_original)

  router.push({ name: 'carpetaRecibida', params: { id: item.carpeta.id } })
}

async function descargarElemento(item: SharedFileItem | SharedFolderItem) {
  if (item.tipo === 'file') {
    await downloadFileService(item.archivo.id, item.archivo.nombre_original)
  } else {
    await downloadFolderService(item.carpeta.id, item.carpeta.nombre_original)
  }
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

      <DescargarSeleccionButton v-if="selectedStore.hayItems" />
    </div>

    <ItemsTabla
      :columnas="['Nombre', 'Propietario', 'Tamaño', 'Fecha Compartido', 'Acciones']"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Los archivos y carpetas que compartan contigo se mostrarán aquí."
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
          {{ item.tipo === 'file' ? formatearTamañoService(item.archivo.tamaño_bytes) : '-' }}
        </TableCell>
        <TableCell class="font-medium">
          {{ formatDateService(item.fecha_compartido) }}
        </TableCell>
        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem class="hover:cursor-pointer" @click="descargarElemento(item)">
              <Download />
              Descargar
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
