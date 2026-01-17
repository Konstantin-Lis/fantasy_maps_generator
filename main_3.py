

from clean_generator_v3 import *

'''
Задачи:
    01. Сделать всё хранение не в одной структуре данных, а в нескольких



Примечания:
    01. В текущей версии получается совсем без болот. Подумать, как они будут делаться
        Предположение:
            01. Тонкий слой воды на поверхности
            02. Равнина + очень много ручьёв



'''


# Часть 1. Общая карта
# Строим карту высот
def make_map_heights(seed, map_size, frequencies):
    map_heights_base = perlin_noise_v3_simple(seed, map_size, frequencies)
    map_heights_normal = normalize_map(map_heights_base)
    map_ellipsis_filter = make_filter_ellipsis_v2(map_heights_normal)
    map_sea_around = make_sea_around(map_heights_normal, map_ellipsis_filter)

    save_map(f'map_ellipsis_filter_{seed}.txt', map_ellipsis_filter)
    save_map(f'map_heights_sea_{seed}.txt', map_sea_around)

    image_map_sea_around = draw_heights(map_sea_around)
    image_map_sea_around.save(f'map_sea_around_{seed}.png')
    image_map_sea_around.close()

    print('heights done')
    return map_sea_around, map_ellipsis_filter


# Льём воду
def make_map_water(seed, map_heights, map_filter, spring_prob):
    springs_list = put_springs(seed, map_heights, spring_prob)

    water_list = make_all_water_v2(map_heights, map_filter, springs_list)
    water_list_clean = clean_water(water_list)
    map_water_clean = add_sea(water_list_clean, map_heights)

    save_water_full(f'map_water_heights_{seed}.txt', water_list)
    save_map(f'map_water_{seed}.txt', map_water_clean)

    image_map_water = draw_water(map_heights, map_water_clean)
    image_map_water.save(f'map_water_{seed}.png')
    image_map_water.close()

    print('water_done')
    return map_water_clean


# Размечаем горы, холмы и равнины
def make_map_ground(map_heights, map_water, ground_radius, height_differences):
    map_ground = set_ground_type(map_heights, map_water, ground_radius, height_differences)

    save_map(f'map_ground_{seed}.txt', map_ground)

    image_map_ground = draw_ground(map_ground)
    image_map_ground.save(f'map_ground_{seed}.png')
    image_map_ground.close()

    print('ground_done')
    return map_ground


# Размечаем растительность
def make_map_flora(map_water, water_radius, water_need):
    map_flora = set_flora_type(map_water, water_radius, water_need)

    save_map(f'map_flora_{seed}.txt', map_flora)

    image_map_flora = draw_flora(map_flora)
    image_map_flora.save(f'map_flora_{seed}.png')
    image_map_flora.close()

    print('flora done')
    return map_flora


# Объединяем тип поверхности и тип флоры, сглаживаем типы
def make_map_global(map_ground, map_flora, influence_radius):
    map_global_type_base = set_global_type_base(map_ground, map_flora)
    map_global_type_clean = clean_global_type(map_global_type_base, influence_radius)

    save_map(f'map_global_type_clean_{seed}.txt', map_global_type_clean)

    '''
    Позже исправить (ещё одну функцию или как-нибудь ещё)

    image_map_global_base = draw_global(map_global_base)
    image_map_global_base.save(f'map_global_base_{seed}.png')
    image_map_global_base.close()
    '''

    image_map_global_clean = draw_global(map_global_type_clean, point_size=5)
    image_map_global_clean.save(f'map_global_type_clean_{seed}.png')
    image_map_global_clean.close()

    print('global done')
    return map_global_type_clean


# Часть 2. Биомы и районы
# Разбиваем карту на биомы
def make_bioms(map_global_type_clean, part_size):
    map_parts, parts_nums = divide_map_to_parts(map_global_type_clean, part_size)
    map_bioms_divided = {}

    start = 0
    for part_chor_x in range(parts_nums[0]):
        for part_chor_y in range(parts_nums[1]):
            part_chor = (part_chor_x, part_chor_y)
            print(len(map_parts[part_chor]), len(map_parts[part_chor][0]))
            map_bioms, bioms_num = divide_map_to_bioms(map_parts[part_chor], start)
            print(f'{bioms_num} regions in part {part_chor}')
            start += bioms_num
            map_bioms_divided[part_chor] = map_bioms

    map_bioms_work = merge_map_parts(map_bioms_divided, parts_nums)
    map_bioms_merged = merge_bioms(map_bioms_work, map_global_type_clean)

    save_map(f'map_bioms_{seed}.txt', map_bioms_merged)

    print('bioms done')
    return map_bioms_merged


# Вторая версия расстановки поселений (близость к воде не влияет, мы роем колодцы)
def make_settlements_v2(seed, all_map, dead_bioms, min_settlement_area):
    map_alive = find_alive_cells_v2(all_map, dead_bioms)
    settlements = set_settlements_v3(seed, map_alive, min_settlement_area)

    save_map(f'settlements_v2_{seed}.txt', settlements)

    print('settlements v2 done')
    return settlements


def make_roads_v2(map_settlements, map_global_type_clean, max_road_length):
    roads = put_roads(map_settlements, max_road_length)
    save_roads(f'roads_v2_{max_road_length}_{seed}.txt', roads)

    img = draw_roads(map_settlements, map_global_type_clean, roads)
    img.save(f'map_settlements_roads_{max_road_length}_{seed}.png')
    img.close()

    print('roads v2 done')
    return roads


# Часть 4. Королевства
def make_kingdoms(seed, map_global_type_clean, roads, max_kingdoms, max_turns):
    roads_lengths = settlements_roads_to_graph(roads)
    nums, stats = count_neighbours_nums(roads)
    nums2, stats2 = correct_statistics(map_global_type_clean, nums, stats)

    kingdoms, settl_status = kingdoms_wars(seed, roads_lengths, nums2, max_kingdoms, max_turns)
    save_kingdoms_settlements_to_json(kingdoms, f'kingdoms_{seed}.json',
                                      settl_status, f'settlements_{seed}.json')

    print('kingdoms done')
    return kingdoms, settl_status


def make_territories(map_global_type_clean, settl_status, map_settlements, roads, dead_bioms, settl_area, colors):
    map_kingdoms = set_kingdoms_territory(map_global_type_clean, settl_status, dead_bioms, settl_area)
    save_map(f'map_kingdoms_{seed}.txt', map_kingdoms)
    print('territories placed')

    img = draw_kingdoms_roads(map_kingdoms, map_global_type_clean, map_settlements, roads, colors)
    img.save(f'map_kingdoms_{max_road_length}_{seed}.png')
    img.close()

    print('territories done')
    return map_kingdoms














# Рабочая зона
# Параметры генерации
seed = 3
map_size = (3000, 2000)
frequencies = (100, 125, 200, 250, 500)
spring_prob = 0.001
ground_radius = 3
height_differences = (0.02, 0.05)
water_radius = 20
water_need = (3, 100)
influence_radius = 4

part_size = 120
dead_bioms = ['WATER', 'SWAMP', 'STONES', 'SANDS', 'ERROR']
min_settlement_area = 150
max_road_length = 220

max_kingdoms = 150
max_kingdoms_turns = 100000
settl_area = 150
colors = [
    (255, 255, 255), (255, 255, 192), (255, 255, 128), (255, 255, 64), (255, 255, 0),
    (255, 192, 255), (255, 192, 192), (255, 192, 128), (255, 192, 64), (255, 192, 0),
    (255, 128, 255), (255, 128, 192), (255, 128, 128), (255, 128, 64), (255, 128, 0),
    (255, 64, 255), (255, 64, 192), (255, 64, 128), (255, 64, 64), (255, 64, 0),
    (255, 0, 255), (255, 0, 192), (255, 0, 128), (255, 0, 64), (255, 0, 0),
    (192, 255, 255), (192, 255, 192), (192, 255, 128), (192, 255, 64), (192, 255, 0),
    (192, 192, 255), (192, 192, 192), (192, 192, 128), (192, 192, 64), (192, 192, 0),
    (192, 128, 255), (192, 128, 192), (192, 128, 128), (192, 128, 64), (192, 128, 0),
    (192, 64, 255), (192, 64, 192), (192, 64, 128), (192, 64, 64), (192, 64, 0),
    (192, 0, 255), (192, 0, 192), (192, 0, 128), (192, 0, 64), (192, 0, 0),
    (128, 255, 255), (128, 255, 192), (128, 255, 128), (128, 255, 64), (128, 255, 0),
    (128, 192, 255), (128, 192, 192), (128, 192, 128), (128, 192, 64), (128, 192, 0),
    (128, 128, 255), (128, 128, 192), (128, 128, 128), (128, 128, 64), (128, 128, 0),
    (128, 64, 255), (128, 64, 192), (128, 64, 128), (128, 64, 64), (128, 64, 0),
    (128, 0, 255), (128, 0, 192), (128, 0, 128), (128, 0, 64), (128, 0, 0),
    (64, 255, 255), (64, 255, 192), (64, 255, 128), (64, 255, 64), (64, 255, 0),
    (64, 192, 255), (64, 192, 192), (64, 192, 128), (64, 192, 64), (64, 192, 0),
    (64, 128, 255), (64, 128, 192), (64, 128, 128), (64, 128, 64), (64, 128, 0),
    (64, 64, 255), (64, 64, 192), (64, 64, 128), (64, 64, 64), (64, 64, 0),
    (64, 0, 255), (64, 0, 192), (64, 0, 128), (64, 0, 64), (64, 0, 0),
    (0, 255, 255), (0, 255, 192), (0, 255, 128), (0, 255, 64), (0, 255, 0),
    (0, 192, 255), (0, 192, 192), (0, 192, 128), (0, 192, 64), (0, 192, 0),
    (0, 128, 255), (0, 128, 192), (0, 128, 128), (0, 128, 64), (0, 128, 0),
    (0, 64, 255), (0, 64, 192), (0, 64, 128), (0, 64, 64), (0, 64, 0),
    (0, 0, 192), (0, 0, 128), (0, 0, 64), (0, 0, 0),

    # Добавочные цвета
    (224, 255, 255), (224, 255, 192), (224, 255, 128), (224, 255, 64), (224, 255, 0),
    (224, 192, 255), (224, 192, 192), (224, 192, 128), (224, 192, 64), (224, 192, 0),
    (224, 128, 255), (224, 128, 192), (224, 128, 128), (224, 128, 64), (224, 128, 0),
    (224, 64, 255), (224, 64, 192), (224, 64, 128), (224, 64, 64), (224, 64, 0),
    (224, 0, 255), (224, 0, 192), (224, 0, 128), (224, 0, 64), (224, 0, 0),
    (160, 255, 255), (160, 255, 192), (160, 255, 128), (160, 255, 64), (160, 255, 0),
    (160, 192, 255), (160, 192, 192), (160, 192, 128), (160, 192, 64), (160, 192, 0),
    (160, 128, 255), (160, 128, 192), (160, 128, 128), (160, 128, 64), (160, 128, 0),
    (160, 64, 255), (160, 64, 192), (160, 64, 128), (160, 64, 64), (160, 64, 0),
    (160, 0, 255), (160, 0, 192), (160, 0, 128), (160, 0, 64), (160, 0, 0),

]







# Сама генерация
# Перепроверь поселения (имя сохраняемого файла)
map_global = load_all_map(f'map_global_type_clean_{seed}.txt', 'str')
map_settlements = load_all_map(f'settlements_v2_{seed}.txt', 'str')



settl_status = load_settlements_json(f'settlements_{seed}.json')
roads = load_roads(f'roads_v2_{max_road_length}_{seed}.txt')
map_territories = make_territories(map_global, settl_status, map_settlements, roads, dead_bioms, settl_area, colors)








'''
Полная генерация с 0


start_time = time.time()
map_heights, map_filter = make_map_heights(seed, map_size, frequencies)
heights_time = time.time()
map_water_clean = make_map_water(seed, map_heights, map_filter, spring_prob)
water_time = time.time()
map_ground = make_map_ground(map_heights, map_water, ground_radius, height_differences)
ground_time = time.time()
map_flora = make_map_flora(map_water, water_radius, water_need)
flora_time = time.time()
map_global = make_map_global(map_ground, map_flora, influence_radius)
global_time = time.time()
map_bioms = make_bioms(map_global_type_clean, part_size)
bioms_time = time.time()
map_settlements = make_settlements_v2(seed, map_global_type_clean, dead_bioms, min_settlement_area)
settlements_time = time.time()
roads = make_roads_v2(map_settlements, map_global_type_clean, max_road_length)
roads_time = time.time()
kingdoms, settl_status = make_kingdoms(seed, map_global_type_clean, roads, max_kingdoms, max_kingdoms_turns)
kingdoms_time = time.time()






print(f'heights: {heights_time - start_time}\n'
      f'water: {water_time - heights_time}\n'
      f'ground: {ground_time - water_time}\n'
      f'flora: {flora_time - ground_time}\n'
      f'global: {global_time - flora_time}\n'
      f'-----------------------------\n'
      f'TOTAL TIME: {global_time - start_time}')

'''
