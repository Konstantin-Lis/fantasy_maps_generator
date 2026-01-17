import random
from PIL import Image, ImageDraw
import time
import json

'''
1 лист это 30*21см. (30*60)х(20*60) миль, 3000*2000 км. Надо попробовать сделать генерацию (70 минут)

Получается интересная вещь. Первая координата х - определяется по горизонтали и задаёт столбец,
но в списках первая координата будет определять строку (row), то есть, будет вертикальной.
Поэтому, чтобы всё было интуитивно, при создании изображения мы будем как бы транспонировать нашу карту,
а в основной программе х будет вертикальной.
Да, это не самая интуитивная вещь, но обратная история, когда х - горизонталь, намного хуже.


Слои карты:
height - карта высот
figure_filter - фильтр, накладываемый на изначальную карту высот
'''

'''
Как v2, но данные разнесены по разным спискам и файлам
'''




def perlin_noise_v3_simple(seed: int, map_size: tuple[int, int], frequencies: tuple):
    # Проверка корректности ввода
    for i in frequencies:
        if map_size[0] % i != 0:
            print('incorrect input')
            return
    for i in frequencies:
        if map_size[1] % i != 0:
            print('incorrect input')
            return

    # Создаём итоговую матрицу и заполняем её нулями
    map_heights = [[0.0 for _ in range(map_size[1] + 1)] for _ in range(map_size[0] + 1)]

    random.seed(seed)
    for frequency in frequencies:
        print(f'frequency: {frequency}')
        # Создаём матрицы (сетку, значения и вектора)
        # Карта нарезается на прямоугольники по main_points
        # В каждой вершине имеем свой вектор. Нам важен его коэффициент наклона k (z = k*x + b) по x и y
        x_main_points_num = map_size[0] // frequency + 1
        y_main_points_num = map_size[1] // frequency + 1

        vectors = [[[random.random() - 0.5, random.random() - 0.5] for _ in range(y_main_points_num)] for _ in
                   range(x_main_points_num)]

        # Заполняем матрицу значений
        for x_point in range(x_main_points_num - 1):
            for y_point in range(y_main_points_num - 1):
                for place_x in range(frequency):
                    for place_y in range(frequency):
                        z_result = 0
                        # Каждую точку нашего прямоугольника высчитываем исходя из 4-х угловых точек прямоугольника
                        # Первое слагаемое - вклад коэффициента по х, второе - по y
                        zx_0_0 = vectors[x_point][y_point][0] * place_x / frequency
                        zy_0_0 = vectors[x_point][y_point][1] * place_y / frequency
                        zx_0_1 = vectors[x_point][y_point + 1][0] * place_x / frequency
                        zy_0_1 = (-1) * vectors[x_point][y_point + 1][1] * (frequency - place_y) / frequency
                        zx_1_0 = (-1) * vectors[x_point + 1][y_point][0] * (frequency - place_x) / frequency
                        zy_1_0 = vectors[x_point + 1][y_point][1] * place_y / frequency
                        zx_1_1 = (-1) * vectors[x_point + 1][y_point + 1][0] * (frequency - place_x) / frequency
                        zy_1_1 = (-1) * vectors[x_point + 1][y_point + 1][1] * (frequency - place_y) / frequency

                        z_0_0 = zx_0_0 + zy_0_0
                        z_0_1 = zx_0_1 + zy_0_1
                        z_1_0 = zx_1_0 + zy_1_0
                        z_1_1 = zx_1_1 + zy_1_1

                        z_result += z_0_0 * (frequency - place_x) * (frequency - place_y) / frequency ** 2
                        z_result += z_0_1 * (frequency - place_x) * place_y / frequency ** 2
                        z_result += z_1_0 * place_x * (frequency - place_y) / frequency ** 2
                        z_result += z_1_1 * place_x * place_y / frequency ** 2

                        map_heights[x_point * frequency + place_x][y_point * frequency + place_y] += z_result

    return map_heights


def normalize_map(map_heights):
    arr_shape = (len(map_heights), len(map_heights[0]))

    # Находим минимальный и максимальный элементы, сразу сдвигаем максимальный (мини-оптимизация)
    min_el = map_heights[0][0]
    max_el = map_heights[0][0]
    for row in map_heights:
        for el in row:
            if min_el > el:
                min_el = el
            if max_el < el:
                max_el = el
    max_el -= min_el

    # Сдвигаем все элементы, чтобы минимум был в 0 и делим на максимум, ставя его в 1
    # Потом возводим в квадрат (для чего-то) или не возводим, я хз, нихрена не работает
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            map_heights[x_chor][y_chor] -= min_el
            map_heights[x_chor][y_chor] /= max_el
            map_heights[x_chor][y_chor] **= 2

    return map_heights


def draw_heights(map_heights):
    arr_shape = (len(map_heights), len(map_heights[0]))
    img = Image.new('RGB', arr_shape)
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            gray_value = int(map_heights[x][y] * 255)
            color = (gray_value, gray_value, gray_value)
            img.putpixel((x, y), color)
    return img


def make_filter_ellipsis_v2(map_heights):
    arr_shape = (len(map_heights), len(map_heights[0]))
    center = (arr_shape[0] / 2, arr_shape[1] / 2)

    x_rad = arr_shape[0] / 2.05
    y_rad = arr_shape[1] / 2.05

    map_ellipsis_filter = [[0.0 for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            ellips_value = ((x_chor - center[0]) / x_rad) ** 2 + ((y_chor - center[1]) / y_rad) ** 2
            if ellips_value <= 1:
                map_ellipsis_filter[x_chor][y_chor] = 1 - ellips_value
            else:
                map_ellipsis_filter[x_chor][y_chor] = 0

    return map_ellipsis_filter


def make_sea_around(map_height, map_filter):
    arr_shape = (len(map_height), len(map_height[0]))

    map_sea_around = [[0.0 for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            map_sea_around[x_chor][y_chor] = map_height[x_chor][y_chor] * map_filter[x_chor][y_chor]

    return map_sea_around


def save_map(address: str, all_map: list[list[dict]]):
    arr_shape = (len(all_map), len(all_map[0]))
    save_file = open(address, 'w')
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            save_file.write(f'{x} {y} {all_map[x][y]}\n')
    save_file.close()


def load_all_map(address: str, param_type: str):
    load_file = open(address, 'r')
    lines = load_file.readlines()

    arr_shape_work = lines[-1].split()
    arr_shape = (int(arr_shape_work[0]) + 1, int(arr_shape_work[1]) + 1)

    all_map = [[0 for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]
    for line in lines:
        point = line.split()
        x_chor = int(point[0])
        y_chor = int(point[1])
        if param_type == 'float':
            all_map[x_chor][y_chor] = float(point[2])
        elif param_type == 'bool':
            if point[2] == 'True':
                all_map[x_chor][y_chor] = True
            else:
                all_map[x_chor][y_chor] = False
        elif param_type == 'str':
            all_map[x_chor][y_chor] = point[2]
        elif param_type == 'int':
            all_map[x_chor][y_chor] = int(point[2])
    load_file.close()

    return all_map


def put_springs(seed, map_heights, spring_prob):
    random.seed(seed)
    arr_shape = (len(map_heights), len(map_heights[0]))

    springs_list = []
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_heights[x_chor][y_chor] != 0:
                if random.random() < spring_prob:
                    springs_list.append((x_chor, y_chor, map_heights[x_chor][y_chor]))

    return springs_list


def make_all_water_v2(map_heights, map_filter, springs_list, point_size=1 / 2000, turns=1000):
    water_list = []
    new_grid = map_heights.copy()
    for turn in range(turns):
        print(f'water_turn: {turn + 1}')
        new_water = []
        for point in water_list:
            if point[3]:
                new_water.append(point)
                continue
            arr = [
                (point[0] + 1, point[1]),
                (point[0] + 1, point[1] + 1),
                (point[0], point[1] + 1),
                (point[0] - 1, point[1] + 1),
                (point[0] - 1, point[1]),
                (point[0] - 1, point[1] - 1),
                (point[0], point[1] - 1),
                (point[0] + 1, point[1] - 1), ]
            min_height = point[2]
            new_index = -1
            for i in range(8):
                height = new_grid[arr[i][0]][arr[i][1]]
                if height < min_height:
                    min_height = height
                    new_index = i
            if map_filter[arr[new_index][0]][arr[new_index][1]] > 0:
                if new_index >= 0:
                    new_grid[point[0]][point[1]] -= point_size
                    new_water.append((arr[new_index][0], arr[new_index][1], min_height, False))
                    new_grid[arr[new_index][0]][arr[new_index][1]] += point_size
                else:
                    new_water.append((point[0], point[1], min_height, True))

        for point in springs_list:
            arr = [(point[0] + 1, point[1]),
                   (point[0] + 1, point[1] + 1),
                   (point[0], point[1] + 1),
                   (point[0] - 1, point[1] + 1),
                   (point[0] - 1, point[1]),
                   (point[0] - 1, point[1] - 1),
                   (point[0], point[1] - 1),
                   (point[0] + 1, point[1] - 1),
                   ]
            min_height = point[2]
            new_index = -1
            for i in range(8):
                height = new_grid[arr[i][0]][arr[i][1]]
                if height < min_height:
                    min_height = height
                    new_index = i
            if new_index >= 0 and map_filter[arr[new_index][0]][arr[new_index][1]] > 0:
                new_water.append((arr[new_index][0], arr[new_index][1], min_height, False))
                new_grid[arr[new_index][0]][arr[new_index][1]] = min_height + point_size

        water_list = new_water.copy()

    return water_list


# Принимает "рабочую версию" water_list с лишними данными и преобразует её в выходную
def clean_water(water_list):
    result_water = set()
    for point in water_list:
        result_water.add((point[0], point[1]))
    return list(result_water)


# Дополняет "чистую" версию water_list, добавляя в неё воду вокруг континента
def add_sea(water_list, map_filter):
    arr_shape = (len(map_filter), len(map_filter[1]))
    map_water = [[False for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_filter[x_chor][y_chor] == 0:
                map_water[x_chor][y_chor] = True
            else:
                map_water[x_chor][y_chor] = False
    for point in water_list:
        map_water[point[0]][point[1]] = True
    return map_water


def save_water_full(address: str, water_list: list[list[int, int, float, bool]]):
    save_file = open(address, 'w')
    for point in water_list:
        save_file.write(f'{point[0]} {point[1]} {point[2]} {point[3]}\n')
    save_file.close()


def load_water_full(address: str):
    load_file = open(address, 'r')
    water_list = []
    lines = load_file.readlines()
    for line in lines:
        point = line.split()
        water_list.append([int(point[0]), int(point[1]), float(point[2]), bool(point[3])])
    return water_list


def draw_water(map_heights, map_water):
    arr_shape = (len(map_heights), len(map_heights[0]))
    img = Image.new('RGB', arr_shape)
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if map_water[x][y]:
                color = (0, 0, 255)
            else:
                gray_value = int(map_heights[x][y] * 255)
                color = (gray_value, gray_value, gray_value)
            img.putpixel((x, y), color)
    return img


# По перепаду высот в радиусе определяем тип местности (горы, холмы, равнины) + вода
def set_ground_type(map_heights, map_water, height_radius=3, heights_differences=(0.02, 0.05)):
    arr_shape = (len(map_heights), len(map_heights[0]))
    map_ground = [['' for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_water[x_chor][y_chor]:
                map_ground[x_chor][y_chor] = 'WATER'
            else:
                min_val = 1
                max_val = 0
                for x_shift in range(height_radius * 2 + 1):
                    for y_shift in range(height_radius * 2 + 1):
                        x = x_chor - height_radius + x_shift
                        y = y_chor - height_radius + y_shift
                        if (0 <= x < arr_shape[0]) and (0 <= y < arr_shape[1]):
                            act_val = map_heights[x][y]
                            if act_val < min_val:
                                min_val = act_val
                            if act_val > max_val:
                                max_val = act_val
                diff = max_val - min_val
                if diff < heights_differences[0]:
                    map_ground[x_chor][y_chor] = 'FLAT'
                elif diff < heights_differences[1]:
                    map_ground[x_chor][y_chor] = 'HILLS'
                else:
                    map_ground[x_chor][y_chor] = 'MOUNTAINS'
    return map_ground


def draw_ground(map_ground):
    arr_shape = (len(map_ground), len(map_ground[0]))
    img = Image.new('RGB', arr_shape)
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if map_ground[x][y] == 'WATER':
                color = (0, 0, 255)
            elif map_ground[x][y] == 'FLAT':
                color = (0, 255, 0)
            elif map_ground[x][y] == 'HILLS':
                color = (127, 127, 0)
            else:
                color = (63, 63, 63)
            img.putpixel((x, y), color)
    return img


# Создаём флору по количеству воды вокруг
def set_flora_type(map_water, radius=20, need_water=(1, 60)):
    arr_shape = (len(map_water), len(map_water[0]))
    map_flora = [['' for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    # Блок влияния
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_water[x_chor][y_chor]:
                map_flora[x_chor][y_chor] = 'WATER'
            else:
                water_num = 0

                for x_shift in range(radius * 2 + 1):
                    for y_shift in range(radius * 2 + 1):
                        x = x_chor - radius + x_shift
                        y = y_chor - radius + y_shift
                        if (0 <= x < arr_shape[0]) and (0 <= y < arr_shape[1]):
                            if map_water[x][y]:
                                water_num += 1

                if water_num < need_water[0]:
                    map_flora[x_chor][y_chor] = 'DESERT'
                elif water_num < need_water[1]:
                    map_flora[x_chor][y_chor] = 'GRASS'
                else:
                    map_flora[x_chor][y_chor] = 'FOREST'

    return map_flora


def draw_flora(flora_types_list):
    arr_shape = (len(flora_types_list), len(flora_types_list[0]))
    img = Image.new('RGB', arr_shape)
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if flora_types_list[x][y] == 'WATER':
                color = (0, 0, 255)
            elif flora_types_list[x][y] == 'GRASS':
                color = (0, 255, 0)
            elif flora_types_list[x][y] == 'FOREST':
                color = (0, 127, 0)
            else:
                color = (63, 63, 63)
            img.putpixel((x, y), color)
    return img


# Задаём глобальный тип клетки
def set_global_type_base(map_ground, map_flora):
    arr_shape = (len(map_ground), len(map_ground[0]))
    map_global_type_base = [['' for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    ground_flora_types = {
        ('WATER', 'WATER'): 'WATER',
        ('WATER', 'FOREST'): 'SWAMP',  # болото
        ('WATER', 'GRASS'): 'SWAMP',
        ('WATER', 'DESERT'): 'ERROR',
        ('FLAT', 'WATER'): 'SWAMP',
        ('FLAT', 'FOREST'): 'FLAT-FOREST',
        ('FLAT', 'GRASS'): 'FLAT-GRASS',
        ('FLAT', 'DESERT'): 'SANDS',
        ('HILLS', 'WATER'): 'SWAMP',
        ('HILLS', 'FOREST'): 'HILLS-FOREST',
        ('HILLS', 'GRASS'): 'HILLS-GRASS',
        ('HILLS', 'DESERT'): 'STONES',
        ('MOUNTAINS', 'WATER'): 'SWAMP',
        ('MOUNTAINS', 'FOREST'): 'MOUNTAINS-FOREST',
        ('MOUNTAINS', 'GRASS'): 'MOUNTAINS-GRASS',
        ('MOUNTAINS', 'DESERT'): 'STONES',
    }

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            map_global_type_base[x_chor][y_chor] = ground_flora_types[
                (map_ground[x_chor][y_chor], map_flora[x_chor][y_chor])]

    return map_global_type_base


# Добавляем "влияние" и сглаживаем глобальный тип местности
def clean_global_type(map_global_type_base, influence=4):
    arr_shape = (len(map_global_type_base), len(map_global_type_base[0]))
    map_global_type_clean = [['' for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            types_nums = {
                'WATER': 0,
                'SWAMP': 0,
                'SANDS': 0,
                'STONES': 0,
                'FLAT-FOREST': 0,
                'FLAT-GRASS': 0,
                'HILLS-FOREST': 0,
                'HILLS-GRASS': 0,
                'MOUNTAINS-FOREST': 0,
                'MOUNTAINS-GRASS': 0,
            }

            for x_shift in range(influence * 2 + 1):
                for y_shift in range(influence * 2 + 1):
                    x = x_chor - influence + x_shift
                    y = y_chor - influence + y_shift
                    if (0 <= x < arr_shape[0]) and (0 <= y < arr_shape[1]):
                        types_nums[map_global_type_base[x][y]] += 1
            new_type = max(types_nums, key=types_nums.get)
            map_global_type_clean[x_chor][y_chor] = new_type

    return map_global_type_clean


# Отрисовываем глобальную карту (с возможностью увеличения размера клетки)
def draw_global(map_global_type_clean, point_size=1):
    arr_shape = (len(map_global_type_clean), len(map_global_type_clean[0]))
    img_shape = (len(map_global_type_clean) * point_size, len(map_global_type_clean[0]) * point_size)
    img = Image.new('RGB', img_shape)
    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if map_global_type_clean[x][y] == 'WATER':
                color = (0, 0, 255)
            elif map_global_type_clean[x][y] == 'SWAMP':
                color = (0, 127, 127)
            elif map_global_type_clean[x][y] == 'STONES':
                color = (63, 63, 63)
            elif map_global_type_clean[x][y] == 'SANDS':
                color = (255, 255, 0)
            elif map_global_type_clean[x][y] == 'FLAT-FOREST':
                color = (0, 127, 0)
            elif map_global_type_clean[x][y] == 'FLAT-GRASS':
                color = (0, 255, 0)
            elif map_global_type_clean[x][y] == 'HILLS-FOREST':
                color = (127, 127, 0)
            elif map_global_type_clean[x][y] == 'HILLS-GRASS':
                color = (127, 255, 0)
            elif map_global_type_clean[x][y] == 'MOUNTAINS-FOREST':
                color = (127, 127, 127)
            elif map_global_type_clean[x][y] == 'MOUNTAINS-GRASS':
                color = (127, 255, 127)
            else:
                color = (0, 0, 0)
            for i in range(point_size):
                for j in range(point_size):
                    img.putpixel((x * point_size + i, y * point_size + j), color)
    return img


# Часть 2. Ландшафтные районы
# Берём клетку и поиском в ширину ищем ей подобные
def width_bypass(mini_map_global_clean, start_cell):
    arr_shape = (len(mini_map_global_clean), len(mini_map_global_clean[0]))
    biom_cells = [start_cell]
    cell_type = mini_map_global_clean[start_cell[0]][start_cell[1]]

    cell_num = 0
    while True:
        cell = biom_cells[cell_num]
        if cell[0] != 0:
            if mini_map_global_clean[cell[0] - 1][cell[1]] == cell_type:
                if (cell[0] - 1, cell[1]) not in biom_cells:
                    biom_cells.append((cell[0] - 1, cell[1]))
        if cell[1] != 0:
            if mini_map_global_clean[cell[0]][cell[1] - 1] == cell_type:
                if (cell[0], cell[1] - 1) not in biom_cells:
                    biom_cells.append((cell[0], cell[1] - 1))
        if cell[0] != arr_shape[0] - 1:
            if mini_map_global_clean[cell[0] + 1][cell[1]] == cell_type:
                if (cell[0] + 1, cell[1]) not in biom_cells:
                    biom_cells.append((cell[0] + 1, cell[1]))
        if cell[1] != arr_shape[1] - 1:
            if mini_map_global_clean[cell[0]][cell[1] + 1] == cell_type:
                if (cell[0], cell[1] + 1) not in biom_cells:
                    biom_cells.append((cell[0], cell[1] + 1))
        cell_num += 1
        if cell_num % 1000 == 999:
            print(cell_num + 1)
        if cell_num == len(biom_cells):
            print(cell_num)
            break

    return biom_cells


# Выделяем часть карты
def cut_map(all_map, starts, ends):
    cut_rows = all_map[starts[0]:ends[0]]
    result = []
    for row in cut_rows:
        result.append(row[starts[1]:ends[1]])
    return result


# Делим карту на части с максимальным размером part_size
def divide_map_to_parts(all_map, part_size):
    arr_shape = (len(all_map), len(all_map[0]))

    x_parts_num = arr_shape[0] // part_size
    y_parts_num = arr_shape[1] // part_size

    if arr_shape[0] % part_size != 0:
        x_parts_num += 1
    if arr_shape[1] % part_size != 0:
        y_parts_num += 1

    parts = {}
    for x in range(x_parts_num):
        for y in range(y_parts_num):
            part = cut_map(
                all_map,
                (x * part_size, y * part_size),
                (min((x + 1) * part_size, arr_shape[0]), min((y + 1) * part_size, arr_shape[1]))
            )
            parts[(x, y)] = part

    return parts, (x_parts_num, y_parts_num)


# Выделяем биомы на карте
def divide_map_to_bioms(mini_map_global_clean, start_reg_num):
    arr_shape = (len(mini_map_global_clean), len(mini_map_global_clean[0]))
    map_bioms = [[0 for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    used_cells = []
    bioms = {}
    reg_num = start_reg_num

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if (x_chor, y_chor) not in used_cells:
                print(f'reg_num: {reg_num}')
                biom = width_bypass(mini_map_global_clean, (x_chor, y_chor))
                used_cells += biom
                bioms[reg_num] = biom
                reg_num += 1

    for key in bioms.keys():
        for cell in bioms[key]:
            map_bioms[cell[0]][cell[1]] = key

    return map_bioms, len(bioms)


# Слияние соседних по горизонтали частей карты
def horizontal_merge(part_l, part_r):
    res_part = []
    for row_num in range(len(part_l)):
        res_part.append(part_l[row_num] + part_r[row_num])
    return res_part


# Соединяем части карты обратно в целую карту
def merge_map_parts(parts, parts_nums: tuple[int, int]):
    big_rows = []
    for x in range(parts_nums[0]):
        part_l = parts[(x, 0)]
        for y in range(parts_nums[1] - 1):
            part_l = horizontal_merge(part_l, parts[(x, y + 1)])
        big_rows.append(part_l)

    result = big_rows[0]
    for x in range(parts_nums[0] - 1):
        result = result + big_rows[x + 1]

    return result


# Меняем номер региона
def change_biom_num(map_global_bioms, start_num, finish_num):  # карта, заменяющий, заменяемый
    arr_shape = (len(map_global_bioms), len(map_global_bioms[0]))

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_global_bioms[x_chor][y_chor] == finish_num:
                map_global_bioms[x_chor][y_chor] = start_num

    return map_global_bioms


# Сливаем биомы (из-за разделения карты могли возникнуть два разных биома одного типа рядом)
def merge_bioms(map_global_bioms, map_global_type_clean):
    arr_shape = (len(map_global_type_clean), len(map_global_type_clean[0]))

    for x_chor in range(arr_shape[0] - 1):
        for y_chor in range(arr_shape[1] - 1):
            if map_global_type_clean[x_chor][y_chor] == map_global_type_clean[x_chor + 1][y_chor] and \
                    map_global_bioms[x_chor][y_chor] != map_global_bioms[x_chor + 1][y_chor]:
                start_num = map_global_bioms[x_chor][y_chor]
                finish_num = map_global_bioms[x_chor + 1][y_chor]
                print(f'{finish_num} to {start_num}')
                map_global_bioms = change_biom_num(map_global_bioms, start_num, finish_num)
                print('changed')
            if map_global_type_clean[x_chor][y_chor] == map_global_type_clean[x_chor][y_chor + 1] and \
                    map_global_bioms[x_chor][y_chor] != map_global_bioms[x_chor][y_chor + 1]:
                start_num = map_global_bioms[x_chor][y_chor]
                finish_num = map_global_bioms[x_chor][y_chor + 1]
                print(f'{finish_num} to {start_num}')
                map_global_bioms = change_biom_num(map_global_bioms, start_num, finish_num)
                print('changed')

    return map_global_bioms


def save_district(address: str, district: list[tuple[int, int]]):
    save_file = open(address, 'w')
    for point in district:
        save_file.write(f'{point[0]} {point[1]}\n')
    save_file.close()


def load_district(address: str):
    district = []
    load_file = open(address, 'r')
    lines = load_file.readlines()
    for line in lines:
        point = line.split()
        district.append((int(point[0]), int(point[1])))
    load_file.close()

    return district


# Вариант 2 - По всей карте поселения, между ними дороги, по графу дорог смотрим и формируем дистрикты
def find_alive_cells_v2(map_global_type_clean, dead_bioms):
    arr_shape = (len(map_global_type_clean), len(map_global_type_clean[0]))
    map_settlements = [['' for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_global_type_clean[x_chor][y_chor] not in dead_bioms:
                map_settlements[x_chor][y_chor] = 'no'
            else:
                map_settlements[x_chor][y_chor] = 'dead'
    print('alive_found')

    return map_settlements


# Радиус измеряется в расстоянии, а не в клетках
def find_area(start_cell, map_settlements, radius):
    area = [start_cell]
    distances = {}
    distances[start_cell] = 0
    parent_cells = {}

    cell_num = 0
    while True:
        cell = area[cell_num]
        if distances[cell] >= radius:
            break

        right_steps = [(cell[0] + 1, cell[1]), (cell[0], cell[1] + 1), (cell[0] - 1, cell[1]), (cell[0], cell[1] - 1)]
        diag_steps = [(cell[0] + 1, cell[1] + 1), (cell[0] - 1, cell[1] + 1), (cell[0] - 1, cell[1] - 1),
                      (cell[0] + 1, cell[1] - 1)]

        for new_cell in right_steps:
            # print(new_cell)
            if map_settlements[new_cell[0]][new_cell[1]] != 'dead' and new_cell not in area:
                new_distance = distances[cell] + 10
                distances[new_cell] = new_distance
                parent_cells[new_cell] = cell

                cell_putted = False
                for sorted_cell_num in range(len(area)):
                    sorted_cell = area[sorted_cell_num]
                    if new_distance < distances[sorted_cell]:
                        area.insert(sorted_cell_num, new_cell)
                        cell_putted = True
                        break
                if not cell_putted:
                    area.append(new_cell)

        for new_cell in diag_steps:
            # print(new_cell)
            if map_settlements[new_cell[0]][new_cell[1]] != 'dead' and new_cell not in area:
                new_distance = distances[cell] + 14
                distances[new_cell] = new_distance
                parent_cells[new_cell] = cell

                cell_putted = False
                for sorted_cell_num in range(len(area)):
                    sorted_cell = area[sorted_cell_num]
                    if new_distance < distances[sorted_cell]:
                        area.insert(sorted_cell_num, new_cell)
                        cell_putted = True
                        break
                if not cell_putted:
                    area.append(new_cell)

        cell_num += 1
        if cell_num == len(area):
            break

    return area


# Забиваем на воду (роем колодцы) и просто расселяемся по всей карте
def set_settlements_v2(seed, map_settlements, min_settl_area):
    random.seed(seed)

    alive_cells = []
    arr_shape = (len(map_settlements), len(map_settlements[0]))
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_settlements[x_chor][y_chor] != 'dead':
                alive_cells.append((x_chor, y_chor))
    save_district('TEST_ALIVE.txt', alive_cells)
    print('alive_configured')

    settlements_num = 0
    while len(alive_cells) > 0:
        settlements_num += 1
        settl_cell = random.choice(alive_cells)
        print(settl_cell)
        area = find_area(settl_cell, map_settlements, min_settl_area)
        print(area)
        print('area found')
        for cell in area:
            map_settlements[cell[0]][cell[1]] = 'area'
            alive_cells.pop(alive_cells.index(cell))
        map_settlements[settl_cell[0]][settl_cell[1]] = 'true'
        print(f'settlements: {settlements_num}/{len(alive_cells)}')
        print('------------------------------')

    return map_settlements


# Как v2, только не плотная
def set_settlements_v3(seed, map_settlements, min_settl_area, turns=10000000):
    random.seed(seed)

    alive_cells = []
    arr_shape = (len(map_settlements), len(map_settlements[0]))
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_settlements[x_chor][y_chor] != 'dead':
                alive_cells.append((x_chor, y_chor))
    save_district('TEST_ALIVE.txt', alive_cells)
    print('alive_configured')

    settlements_num = 0
    areas = []
    for turn in range(turns):
        if turn % 10000 == 9999:
            print(f'turn: {turn + 1}')
        settl_cell = random.choice(alive_cells)
        if map_settlements[settl_cell[0]][settl_cell[1]] == 'no':
            settlements_num += 1
            area = find_area(settl_cell, map_settlements, min_settl_area)
            # print(area)
            for cell in area:
                if map_settlements[cell[0]][cell[1]] != 'dead':
                    map_settlements[cell[0]][cell[1]] = 'area'
            map_settlements[settl_cell[0]][settl_cell[1]] = 'true'
            areas.append(area)
            print(f'settlements: {settlements_num}/{len(alive_cells)}')

    save_roads(f'areas_{seed}.txt', areas)
    return map_settlements


# Блок прокладки дорог
# Обход в ширину с разной длиной шага (радиус в расстоянии, а не в клетках)
def put_roads_from_settlement(map_settlements, start_cell, finish_cells, radius):
    # Часть 1, заполняем карту региона по удаленности от стартовой клетки
    distances = {}
    distances[start_cell] = 0
    parent_cells = {}
    queue = [start_cell]

    cell_num = 0
    while True:
        # print(distances)
        cell = queue[cell_num]
        # print(cell)
        if distances[cell] >= radius:
            break

        right_steps = [(cell[0] + 1, cell[1]), (cell[0], cell[1] + 1), (cell[0] - 1, cell[1]), (cell[0], cell[1] - 1)]
        diag_steps = [(cell[0] + 1, cell[1] + 1), (cell[0] - 1, cell[1] + 1), (cell[0] - 1, cell[1] - 1),
                      (cell[0] + 1, cell[1] - 1)]

        for new_cell in right_steps:
            # print(new_cell)
            if map_settlements[new_cell[0]][new_cell[1]] != 'dead' and new_cell not in queue:
                new_distance = distances[cell] + 10
                distances[new_cell] = new_distance
                parent_cells[new_cell] = cell

                cell_putted = False
                for sorted_cell_num in range(len(queue)):
                    sorted_cell = queue[sorted_cell_num]
                    if new_distance < distances[sorted_cell]:
                        queue.insert(sorted_cell_num, new_cell)
                        cell_putted = True
                        break
                if not cell_putted:
                    queue.append(new_cell)

        for new_cell in diag_steps:
            # print(new_cell)
            if map_settlements[new_cell[0]][new_cell[1]] != 'dead' and new_cell not in queue:
                new_distance = distances[cell] + 14
                distances[new_cell] = new_distance
                parent_cells[new_cell] = cell

                cell_putted = False
                for sorted_cell_num in range(len(queue)):
                    sorted_cell = queue[sorted_cell_num]
                    if new_distance < distances[sorted_cell]:
                        queue.insert(sorted_cell_num, new_cell)
                        cell_putted = True
                        break
                if not cell_putted:
                    queue.append(new_cell)

        cell_num += 1
        if cell_num == len(queue):
            break

    # Часть 2, возвращаемся от финишной клетки к стартовой, составляем дорогу
    roads = []
    # print(queue)
    # print(distances)
    for finish_cell in finish_cells:
        if finish_cell in queue:
            road = []
            cell = finish_cell
            while cell != start_cell:
                road.append(cell)
                try:
                    cell = parent_cells[cell]
                except:
                    print(f'KeyError!!! {cell}\n{parent_cells}')
                    break
            road.append(start_cell)
            roads.append(road)
            # print(road)

    return roads


# От каждого поселения к каждому прокладываем дороги
def put_roads(map_settlements, max_road_length):
    arr_shape = (len(map_settlements), len(map_settlements[0]))

    settlements = []
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_settlements[x_chor][y_chor] == 'true':
                settlements.append((x_chor, y_chor))

    all_roads = []
    for settl1_num in range(len(settlements) - 1):
        set1 = settlements[settl1_num]
        neighbours = []
        for settl2_num in range(settl1_num + 1, len(settlements)):
            set2 = settlements[settl2_num]
            if (set1[0] - set2[0]) ** 2 + (set1[1] - set2[1]) ** 2 <= (max_road_length // 8) ** 2:
                if set1 != set2:
                    neighbours.append(set2)
        roads = put_roads_from_settlement(map_settlements, set1, neighbours, max_road_length)
        all_roads += roads
    return all_roads


def save_roads(address: str, roads: list[list[tuple[int, int]]]):
    save_file = open(address, 'w')
    for road in roads:
        line = ''
        for point in road:
            line += f'{point[0]} {point[1]} '
        line = line[:-1] + '\n'
        save_file.write(line)
    save_file.close()


# Исходя из самого устройства функции save_roads длина каждой линии чётна
def load_roads(address: str):
    roads = []
    load_file = open(address, 'r')
    lines = load_file.readlines()
    for line in lines:
        road_line = line.split()
        road = []
        for point_num in range(len(road_line) // 2):
            road.append((int(road_line[point_num * 2]), int(road_line[point_num * 2 + 1])))
        roads.append(road)
    load_file.close()

    return roads


def draw_roads(map_settlements, map_global_type_clean, roads, point_size=5):
    arr_shape = (len(map_settlements), len(map_settlements[0]))
    settlements = []
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_settlements[x_chor][y_chor] == 'true':
                settlements.append((x_chor, y_chor))

    img = draw_global(map_global_type_clean, point_size)
    img_draw = ImageDraw.Draw(img)
    for road in roads:
        new_road = []
        for pair in road:
            new_road.append((pair[0] * 5 + 2, pair[1] * 5 + 2))
        img_draw.line(new_road, (0, 0, 0))
    for settl in settlements:
        img_draw.point((settl[0] * 5 + 2, settl[1] * 5 + 2), (255, 255, 255))

    return img


'''
Часть ?. Определяем размеры поселений
В основном по 5 дорог на поселение
Соответственно, примитивно (по количеству рёбер) определить не выйдет
Будем "запускать муравьёв"


01. Для каждой дороги вычисляем её длину
02. Для каждого поселения ищем соседей в определённом радиусе
03. Идём до каждого из соседей кратчайшим (возможно, несколько кратчайших) путём
04. Для каждого посещённого по пути поселения (считая старт и финиш) добавляем +1 к размеру
05. Для поселений на берегу ещё +х к размеру
06. Смотрим и думаем


Разложение "кол-во соседей - кол-во поселений" таково:
{2: 1106, 5: 5393, 4: 5066, 3: 3033, 6: 2341, 7: 263, 1: 209, 8: 11}

Попробуем по количеству дорог (порт получает x2):
{2: 989, 5: 5387, 4: 5179, 3: 2849, 6: 2525, 7: 263, 1: 161, 8: 63, 10: 6}
И порт +2:
{2: 941, 5: 5571, 4: 5179, 3: 2897, 6: 2393, 7: 269, 1: 161, 8: 11}


Оставляем вариант с х2 и начинаем "эпоху войн":
01. Каждое поселение объявляется королевством. Сила это func(size)
02. Пока не надоест:
        Для каждой пары соседних королевств определяем, какое гораздо сильнее (чтобы спокойно мочь захватить)
        Если какое-то сильнее, то:
            Более сильное захватывает более слабое и присоединяет его к себе (размер увеличивается)
        Иначе:
            Ничего
        Если несколько сильных претендуют на одно слабое и есть одно абсолютно сильное:
            Абсолютно сильное захватывает слабое
        Иначе:
            Ничего

По итогам всего - отрисовываем карту королевств


'''


# Считаем длину дороги
def get_road_length(road: list[tuple[int, int]]):
    length = 0
    for point_num in range(len(road) - 1):
        if road[point_num][0] != road[point_num + 1][0] and road[point_num][1] != road[point_num + 1][1]:
            length += 14
        else:
            length += 10
    return length


# Преобразуем дороги в матрицу смежности взвешенного графа
def settlements_roads_to_graph(roads):
    roads_lengths = {}
    for road in roads:
        length = get_road_length(road)
        if road[0] in roads_lengths.keys():
            roads_lengths[road[0]][road[-1]] = length
        else:
            roads_lengths[road[0]] = {road[-1]: length}

        if road[-1] in roads_lengths.keys():
            roads_lengths[road[-1]][road[0]] = length
        else:
            roads_lengths[road[-1]] = {road[0]: length}

    return roads_lengths


# Просто поглядеть на статистику (на город число соседей и на число соседей число городов)
def count_neighbours_nums(roads):
    neighbours_nums = {}
    for road in roads:
        if road[0] in neighbours_nums.keys():
            neighbours_nums[road[0]] += 1
        else:
            neighbours_nums[road[0]] = 1

        if road[-1] in neighbours_nums.keys():
            neighbours_nums[road[-1]] += 1
        else:
            neighbours_nums[road[-1]] = 1

    statistics = {}
    for val in neighbours_nums.values():
        statistics[val] = 0
    for point in neighbours_nums.keys():
        statistics[neighbours_nums[point]] += 1

    return neighbours_nums, statistics


def correct_statistics(map_global_type_clean: list, neighbours_nums: dict, stats: dict):
    settls = neighbours_nums.keys()

    for sett in settls:
        is_port = False
        if map_global_type_clean[sett[0] + 1][sett[1]] == 'WATER':
            is_port = True
        elif map_global_type_clean[sett[0]][sett[1] + 1] == 'WATER':
            is_port = True
        elif map_global_type_clean[sett[0] - 1][sett[1]] == 'WATER':
            is_port = True
        elif map_global_type_clean[sett[0]][sett[1] - 1] == 'WATER':
            is_port = True

        if is_port:
            size = neighbours_nums[sett]
            neighbours_nums[sett] = size + 2
            stats[size] -= 1
            if size + 2 in stats.keys():
                stats[size + 2] += 1
            else:
                stats[size + 2] = 1

    return neighbours_nums, stats


'''
Как происходит захват и удержание территорий:
01. Все поселения сами по себе
02. Каждое поселение влияет на каждое (и на себя тоже)
03. Если входящее влияние соседа больше, чем сумма всех остальных влияний, то ты захвачен
На тебя по-прежнему могут влиять, но твоим влиянием пользуется твой хозяин 


На каждое поселение считается входящее влияние от соседних королевств (и от хозяина тоже)

'''

def drop_dead_kingdoms(kingdoms: dict):
    alive_kingdoms = {}
    for key in kingdoms.keys():
        if kingdoms[key]['power'] > 0:
            alive_kingdoms[key] = kingdoms[key]

    return alive_kingdoms


def kingdoms_wars(seed, roads_lengths: dict, neighbours_nums, max_kingdoms=100, max_turns=10000):
    random.seed(seed)

    kingdoms = {}
    settlements = list(roads_lengths.keys())
    settl_status = {}

    # Создаём первичные королевства
    for key_num in range(len(settlements)):
        kingdoms[key_num] = {
            'power': neighbours_nums[settlements[key_num]] ** 2,
            'settlements': [key_num],
            'neighbour_settlements': [],
        }
        settl_status[key_num] = {
            'chors': settlements[key_num],
            'owner': key_num,
            'neighbour_kingdoms': [],
            'neighbour_settlements': [],
            'incoming_influence': {},
        }

    # Заполняем соседей
    for key in kingdoms.keys():
        capital = kingdoms[key]['settlements'][0]
        neighs = list(roads_lengths[settlements[capital]].keys())
        for neighbour in neighs:
            kingdoms[key]['neighbour_settlements'].append(settlements.index(neighbour))
            settl_status[key]['neighbour_kingdoms'].append(settlements.index(neighbour))
            settl_status[key]['neighbour_settlements'].append(settlements.index(neighbour))

    for turn in range(max_turns):
        # Заполняем входящее влияние
        for settl_num in range(len(settlements)):
            incoming = {}
            for neigh_num in settl_status[settl_num]['neighbour_kingdoms']:
                incoming[neigh_num] = kingdoms[neigh_num]['power']
            settl_status[settl_num]['incoming_influence'] = incoming

        # Завоёвываем соседей
        for kingdom_num in kingdoms.keys():
            power = kingdoms[kingdom_num]['power']
            if len(kingdoms[kingdom_num]['settlements']) > 0:
                capture_chance = 10 / len(kingdoms[kingdom_num]['settlements'])
                for neigh_num in kingdoms[kingdom_num]['neighbour_settlements']:
                    enemy_owner = settl_status[neigh_num]['owner']
                    other_influence = kingdoms[enemy_owner]['power']

                    for inf in settl_status[neigh_num]['incoming_influence'].values():
                        other_influence += inf
                    other_influence -= power
                    if power > other_influence and random.random() < capture_chance:
                        settl_status[neigh_num]['owner'] = kingdom_num

        # Пересчитываем поселения в королевстве
        for kingdom_num in kingdoms.keys():
            kingdoms[kingdom_num]['settlements'] = []
        for settl_num in range(len(settlements)):
            owner = settl_status[settl_num]['owner']
            kingdoms[owner]['settlements'].append(settl_num)

        # Пересчитываем соседние поселения
        for kingdom_num in kingdoms.keys():
            neighs = []
            for settl_num in kingdoms[kingdom_num]['settlements']:
                for neigh in settl_status[settl_num]['neighbour_settlements']:
                    if neigh not in kingdoms[kingdom_num]['settlements']:
                        neighs.append(neigh)
            kingdoms[kingdom_num]['neighbour_settlements'] = list(set(neighs))

        # Пересчитываем силу королевств и определяем количество живых
        alive = 0
        for kingdom_num in kingdoms.keys():
            power = 0
            for settl_num in kingdoms[kingdom_num]['settlements']:
                power += len(settl_status[settl_num]['neighbour_settlements']) ** 2
            kingdoms[kingdom_num]['power'] = power
            if power > 0:
                alive += 1
        print(f'turn: {turn}, alive: {alive}')

        # Прерываем цикл по достижению требуемого количества королевств
        if alive <= max_kingdoms:
            break

    kingdoms = drop_dead_kingdoms(kingdoms)

    return kingdoms, settl_status


def save_kingdoms_settlements_to_json(kingdoms, kingdoms_address, settl_status, settl_address):
    alive_kingdoms = {}
    for key in kingdoms.keys():
        if kingdoms[key]['power'] > 0:
            alive_kingdoms[key] = kingdoms[key]
    with open(kingdoms_address, 'w') as save_file:
        json.dump(alive_kingdoms, save_file)
    with open(settl_address, 'w') as save_file:
        json.dump(settl_status, save_file)


def load_kingdoms_json(address):
    kingdoms = {}
    with open(address, 'r') as load_file:
        kingdoms_base = json.load(load_file)
    for key in kingdoms_base.keys():
        kingdoms[int(key)] = kingdoms_base[key]
    return kingdoms


def load_settlements_json(address):
    settl_status = {}
    with open(address, 'r') as load_file:
        settl_base = json.load(load_file)
    for key in settl_base:
        settl_status[key] = settl_base[key]
        settl_status[key]['chors'] = tuple(settl_base[key]['chors'])
    return settl_status


def set_kingdoms_territory(map_global_type_clean, settl_status: dict, dead_bioms, settl_area):
    arr_shape = (len(map_global_type_clean), len(map_global_type_clean[0]))
    map_kingdom_territories = [[-1 for _ in range(arr_shape[1])] for _ in range(arr_shape[0])]

    settl_nums = list(settl_status.keys())
    color_cells = []
    for key in settl_nums:
        chors = settl_status[key]['chors']
        map_kingdom_territories[chors[0]][chors[1]] = settl_status[key]['owner']
        color_cells.append({
            'chor_x': chors[0],
            'chor_y': chors[1],
            'owner': settl_status[key]['owner'],
            'distation': 0,
            'finished': False,
        })

    while True:
        new_color_cells = []
        stop_flag = True
        for cell in color_cells:
            if not cell['finished']:
                stop_flag = False
                right_step = [
                    (cell['chor_x'] + 1, cell['chor_y']),
                    (cell['chor_x'], cell['chor_y'] + 1),
                    (cell['chor_x'] - 1, cell['chor_y']),
                    (cell['chor_x'], cell['chor_y'] - 1),
                ]
                diag_step = [
                    (cell['chor_x'] + 1, cell['chor_y'] + 1),
                    (cell['chor_x'] - 1, cell['chor_y'] + 1),
                    (cell['chor_x'] - 1, cell['chor_y'] - 1),
                    (cell['chor_x'] + 1, cell['chor_y'] - 1),
                ]

                for new_cell in right_step:
                    if map_kingdom_territories[new_cell[0]][new_cell[1]] == -1:
                        if map_global_type_clean[new_cell[0]][new_cell[1]] not in dead_bioms:
                            map_kingdom_territories[new_cell[0]][new_cell[1]] = cell['owner']
                            if cell['distation'] + 10 >= settl_area:
                                status = {
                                    'chor_x': new_cell[0],
                                    'chor_y': new_cell[1],
                                    'owner': cell['owner'],
                                    'distation': cell['distation'] + 10,
                                    'finished': True,
                                }
                            else:
                                status = {
                                    'chor_x': new_cell[0],
                                    'chor_y': new_cell[1],
                                    'owner': cell['owner'],
                                    'distation': cell['distation'] + 10,
                                    'finished': False,
                                }
                            new_color_cells.append(status)
                for new_cell in diag_step:
                    if map_kingdom_territories[new_cell[0]][new_cell[1]] == -1:
                        if map_global_type_clean[new_cell[0]][new_cell[1]] not in dead_bioms:
                            map_kingdom_territories[new_cell[0]][new_cell[1]] = cell['owner']
                            if cell['distation'] + 14 >= settl_area:
                                status = {
                                    'chor_x': new_cell[0],
                                    'chor_y': new_cell[1],
                                    'owner': cell['owner'],
                                    'distation': cell['distation'] + 10,
                                    'finished': True,
                                }
                            else:
                                status = {
                                    'chor_x': new_cell[0],
                                    'chor_y': new_cell[1],
                                    'owner': cell['owner'],
                                    'distation': cell['distation'] + 10,
                                    'finished': False,
                                }
                            new_color_cells.append(status)

                cell['finished'] = True

        if stop_flag:
            break

        color_cells = new_color_cells.copy()

    return map_kingdom_territories


def color_kingdoms_territories(map_kingdoms, map_global_type_clean, colors, point_size=5):
    arr_shape = (len(map_kingdoms[0]), len((map_kingdoms[1])))
    kingdoms_list = []
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_kingdoms[x_chor][y_chor] not in kingdoms_list:
                kingdoms_list.append((x_chor, y_chor))

    img_shape = (len(map_global_type_clean) * point_size, len(map_global_type_clean[0]) * point_size)
    img = Image.new('RGB', img_shape)

    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if map_global_type_clean[x][y] == 'WATER':
                color = (0, 0, 255)
            else:
                color_index = kingdoms_list.index(map_kingdoms[x][y])
                color = colors[color_index]
            for i in range(point_size):
                for j in range(point_size):
                    img.putpixel((x * point_size + i, y * point_size + j), color)

    return img


# Должна работать быстрее за счёт словарей
def color_kingdoms_territories_v2(map_kingdoms, map_global_type_clean, colors, point_size=5):
    arr_shape = (len(map_kingdoms[0]), len((map_kingdoms[1])))
    kingdoms_list = []
    kingdoms_colors = {}
    free_color_index = 0
    print(f'color: {len(colors)}')
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_kingdoms[x_chor][y_chor] not in kingdoms_list:
                print(free_color_index, map_kingdoms[x_chor][y_chor])
                kingdoms_list.append(map_kingdoms[x_chor][y_chor])
                kingdoms_colors[map_kingdoms[x_chor][y_chor]] = colors[free_color_index]
                free_color_index += 1


    img_shape = (len(map_global_type_clean) * point_size, len(map_global_type_clean[0]) * point_size)
    img = Image.new('RGB', img_shape)

    for x in range(arr_shape[0]):
        for y in range(arr_shape[1]):
            if map_global_type_clean[x][y] == 'WATER':
                color = (0, 0, 255)
            else:
                color = kingdoms_colors[map_kingdoms[x][y]]
            for i in range(point_size):
                for j in range(point_size):
                    img.putpixel((x * point_size + i, y * point_size + j), color)

    return img


def draw_kingdoms_roads(map_kingdoms, map_global_type_clean, map_settlements, roads, colors, point_size=5):
    arr_shape = (len(map_settlements), len(map_settlements[0]))
    settlements = []
    for x_chor in range(arr_shape[0]):
        for y_chor in range(arr_shape[1]):
            if map_settlements[x_chor][y_chor] == 'true':
                settlements.append((x_chor, y_chor))

    img = color_kingdoms_territories_v2(map_kingdoms, map_global_type_clean, colors, point_size)
    img_draw = ImageDraw.Draw(img)
    for road in roads:
        new_road = []
        for pair in road:
            new_road.append((pair[0] * 5 + 2, pair[1] * 5 + 2))
        img_draw.line(new_road, (0, 0, 0))
    for settl in settlements:
        img_draw.point((settl[0] * 5 + 2, settl[1] * 5 + 2), (255, 255, 255))

    return img











