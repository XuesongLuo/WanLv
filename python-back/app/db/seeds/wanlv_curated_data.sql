-- WanLv reusable business seed data.
-- Curated from the 2026-06-02 wanlv.sql backup.
-- Contains only real scenic-area master data and reusable configuration.
-- Excludes DDL, test scenic areas, accounts, personal data, messages, sessions,
-- interaction logs, historical routes, orders, visitors and expired slots.
-- Obvious placeholder contact data and the incorrect Ling Shan district/address
-- in the source backup were normalized during curation.

INSERT INTO `scenic_area` VALUES (3, '东湖植物园', 'dhzwy', '湖北', '武汉', '洪山区', '洪山区', 114.412942, 30.542794, NULL, '08:00-18:00', NULL, NULL, NULL, 114.412942, 30.542794, 14.00, 13.00, 15.00, '{\n  \"west\": 114.406006,\n  \"south\": 30.538333,\n  \"east\": 114.419877,\n  \"north\": 30.547256\n}', 1, 0, 1, '2026-05-06 13:48:56', 1, '2026-05-08 19:41:51');

INSERT INTO `scenic_area` VALUES (4, '灵山胜境', 'LS001', '江苏省', '无锡市', '滨湖区', '无锡市滨湖区马山镇', 120.094611, 31.426641, '国家 AAAAA 级旅游景区，集佛教文化、自然景观、人文体验于一体，是无锡乃至江南地区的重要文旅地标。', '08:00-20:00', NULL, NULL, NULL, 120.094611, 31.426641, 14.00, 14.00, 18.00, '{\n  \"west\": 120.086822,\n  \"south\": 31.419907,\n  \"east\": 120.1024,\n  \"north\": 31.433375\n}', 1, 0, 1, '2026-05-08 19:52:43', 1, '2026-05-08 19:53:17');

INSERT INTO `scenic_geo_feature` VALUES (8, 3, '道路1', 'ROAD', 'LINE', 'WALK', 1786, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      114.406977,\n      30.546781\n    ],\n    [\n      114.40932,\n      30.54495\n    ],\n    [\n      114.41052,\n      30.542727\n    ],\n    [\n      114.409918,\n      30.540766\n    ],\n    [\n      114.412665,\n      30.539194\n    ],\n    [\n      114.414898,\n      30.539902\n    ],\n    [\n      114.41603,\n      30.540361\n    ],\n    [\n      114.417319,\n      30.540107\n    ],\n    [\n      114.417515,\n      30.538358\n    ]\n  ]\n}', 1, 0, '2026-05-08 19:33:55', '2026-05-08 19:33:55');

INSERT INTO `scenic_geo_feature` VALUES (9, 3, '道路2', 'ROAD', 'LINE', 'WALK', 1414, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      114.406977,\n      30.5467\n    ],\n    [\n      114.410499,\n      30.545094\n    ],\n    [\n      114.414242,\n      30.544829\n    ],\n    [\n      114.414182,\n      30.543643\n    ],\n    [\n      114.414225,\n      30.541257\n    ],\n    [\n      114.412642,\n      30.539181\n    ]\n  ]\n}', 1, 0, '2026-05-08 19:34:41', '2026-05-08 19:34:41');

INSERT INTO `scenic_geo_feature` VALUES (10, 4, '道路1', 'ROAD', 'LINE', 'WALK', 3910, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      120.093791,\n      31.420028\n    ],\n    [\n      120.092602,\n      31.422235\n    ],\n    [\n      120.091684,\n      31.421519\n    ],\n    [\n      120.09101,\n      31.423058\n    ],\n    [\n      120.091716,\n      31.425323\n    ],\n    [\n      120.093806,\n      31.427403\n    ],\n    [\n      120.092099,\n      31.429999\n    ],\n    [\n      120.089487,\n      31.431049\n    ],\n    [\n      120.092207,\n      31.431715\n    ],\n    [\n      120.09261,\n      31.430532\n    ],\n    [\n      120.093512,\n      31.430742\n    ],\n    [\n      120.0951,\n      31.428408\n    ],\n    [\n      120.096497,\n      31.429063\n    ],\n    [\n      120.09658,\n      31.431512\n    ],\n    [\n      120.097943,\n      31.431802\n    ],\n    [\n      120.098569,\n      31.429729\n    ],\n    [\n      120.099295,\n      31.428742\n    ],\n    [\n      120.100154,\n      31.4292\n    ],\n    [\n      120.099964,\n      31.431456\n    ],\n    [\n      120.101038,\n      31.43135\n    ]\n  ]\n}', 1, 0, '2026-05-08 20:18:52', '2026-05-08 20:18:52');

INSERT INTO `scenic_geo_feature` VALUES (11, 4, '道路2', 'ROAD', 'LINE', 'WALK', 1721, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      120.093703,\n      31.420211\n    ],\n    [\n      120.095206,\n      31.420933\n    ],\n    [\n      120.094336,\n      31.423285\n    ],\n    [\n      120.097276,\n      31.422722\n    ],\n    [\n      120.097903,\n      31.421257\n    ],\n    [\n      120.101414,\n      31.42285\n    ],\n    [\n      120.100547,\n      31.42445\n    ],\n    [\n      120.10053,\n      31.425135\n    ],\n    [\n      120.102363,\n      31.425316\n    ]\n  ]\n}', 1, 0, '2026-05-08 20:31:32', '2026-05-08 20:31:32');

INSERT INTO `scenic_geo_feature` VALUES (12, 4, '道路3', 'ROAD', 'LINE', 'WALK', 1369, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      120.092604,\n      31.422321\n    ],\n    [\n      120.094698,\n      31.423487\n    ],\n    [\n      120.094646,\n      31.423798\n    ],\n    [\n      120.095237,\n      31.424062\n    ],\n    [\n      120.095798,\n      31.424056\n    ],\n    [\n      120.096787,\n      31.423488\n    ],\n    [\n      120.097624,\n      31.423616\n    ],\n    [\n      120.09785,\n      31.425063\n    ],\n    [\n      120.10013,\n      31.425453\n    ],\n    [\n      120.102386,\n      31.422371\n    ]\n  ]\n}', 1, 0, '2026-05-08 20:32:20', '2026-05-08 20:32:20');

INSERT INTO `scenic_geo_feature` VALUES (13, 4, '道路4', 'ROAD', 'LINE', 'WALK', 1579, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      120.09229,\n      31.422573\n    ],\n    [\n      120.095159,\n      31.423943\n    ],\n    [\n      120.094653,\n      31.425097\n    ],\n    [\n      120.096246,\n      31.425523\n    ],\n    [\n      120.097025,\n      31.426504\n    ],\n    [\n      120.096256,\n      31.427142\n    ],\n    [\n      120.09675,\n      31.427717\n    ],\n    [\n      120.095507,\n      31.427802\n    ],\n    [\n      120.094808,\n      31.427418\n    ],\n    [\n      120.093896,\n      31.426912\n    ],\n    [\n      120.093295,\n      31.426216\n    ],\n    [\n      120.093273,\n      31.425447\n    ],\n    [\n      120.095119,\n      31.425191\n    ]\n  ]\n}', 1, 0, '2026-05-08 20:33:24', '2026-05-08 20:33:24');

INSERT INTO `scenic_geo_feature` VALUES (14, 4, '道路5', 'ROAD', 'LINE', 'WALK', 1299, NULL, '{\n  \"type\": \"LineString\",\n  \"coordinates\": [\n    [\n      120.09874,\n      31.421596\n    ],\n    [\n      120.097305,\n      31.423568\n    ],\n    [\n      120.09564,\n      31.426203\n    ],\n    [\n      120.091793,\n      31.431666\n    ]\n  ]\n}', 1, 0, '2026-05-08 20:33:53', '2026-05-08 20:33:53');

INSERT INTO `scenic_spot` VALUES (9, 3, '入口', 'ENTRANCE', 'ENTRANCE', 'jd001', NULL, NULL, 114.406822, 30.547059, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 0, NULL, 0, 0, 0, 1, '2026-05-08 19:31:33', NULL, '2026-05-08 19:31:33');

INSERT INTO `scenic_spot` VALUES (10, 3, '西出入口', 'ENTRANCE', 'ENTRANCE', 'jd002', NULL, NULL, 114.417487, 30.538447, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 0, NULL, 0, 0, 0, 1, '2026-05-08 19:32:11', NULL, '2026-05-08 19:32:11');

INSERT INTO `scenic_spot` VALUES (11, 3, '客服中心', 'SCENIC_SPOT', 'LOCATION', 'jd003', '客服中心', '客服中心', 114.409739, 30.544258, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 19:32:57', NULL, '2026-05-08 19:32:57');

INSERT INTO `scenic_spot` VALUES (12, 4, '灵山大照壁', 'SCENIC_SPOT', 'LOCATION', 'LS-001', '景区入口处，面朝太湖', '景区第一道视觉门户，青石雕刻，正面有赵朴初题写的“灵山胜境”，适合作为入口打卡点。', 120.099355, 31.421863, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, '携带好身份证', 7, 0, 0, 1, '2026-05-08 19:55:11', 1, '2026-05-08 19:57:06');

INSERT INTO `scenic_spot` VALUES (13, 4, '五明桥', 'SCENIC_SPOT', 'LOCATION', 'LS-002', '大照壁北侧，横跨香水海', '五座石拱桥并列，象征佛教“五明智慧”，连接入口区与核心朝圣区。', 120.099050, 31.422695, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, '携带本人身份证', 7, 0, 0, 1, '2026-05-08 19:56:46', NULL, '2026-05-08 19:56:46');

INSERT INTO `scenic_spot` VALUES (14, 4, '佛足坛', 'SCENIC_SPOT', 'LOCATION', 'LS-003', '五明桥北侧，菩提大道起点', '一对青铜佛足印，象征佛祖圣迹，是游客祈福、朝圣的重要节点。', 120.097998, 31.422749, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 19:57:51', 1, '2026-05-08 19:58:45');

INSERT INTO `scenic_spot` VALUES (15, 4, '五智门', 'SCENIC_SPOT', 'LOCATION', 'LS-004', '佛足坛北侧，核心景区入口', '五门六柱石牌坊，象征五方五佛和六度波罗蜜，是进入核心景区的标志。', 120.097500, 31.423585, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 19:58:34', NULL, '2026-05-08 19:58:34');

INSERT INTO `scenic_spot` VALUES (16, 4, '菩提大道', 'SCENIC_SPOT', 'LOCATION', 'LS-005', '五智门北侧，直通九龙灌浴广场', '约 250 米长的中轴步道，两侧种植菩提树，营造清净禅意氛围。', 120.096763, 31.424623, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 19:59:23', 1, '2026-05-08 19:59:33');

INSERT INTO `scenic_spot` VALUES (17, 4, '九龙灌浴', 'SCENIC_SPOT', 'LOCATION', 'LS-006', '菩提大道北端，中轴核心位置', '灵山标志性动态景观，通过音乐、莲花开合、九龙喷水演绎释迦牟尼诞生场景。', 120.095236, 31.426616, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 2, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:00:20', 1, '2026-05-08 20:05:31');

INSERT INTO `scenic_spot` VALUES (18, 4, '降魔浮雕', 'SCENIC_SPOT', 'LOCATION', 'LS-007', '九龙灌浴北侧，阿育王柱前方', '大型石雕浮雕，表现佛陀战胜魔王诱惑、最终成道的故事。', 120.094697, 31.428059, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:01:18', 1, '2026-05-08 20:13:27');

INSERT INTO `scenic_spot` VALUES (19, 4, '阿育王柱', 'SCENIC_SPOT', 'LOCATION', 'LS-008', '降魔浮雕北侧，祥符禅寺正前方', '仿古印度阿育王柱，四狮柱头象征佛法传播四方，是中轴线重要地标。', 120.094096, 31.428358, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:01:51', 1, '2026-05-08 20:14:17');

INSERT INTO `scenic_spot` VALUES (20, 4, '百子戏弥勒', 'SCENIC_SPOT', 'LOCATION', 'LS-009', '阿育王柱与祥符禅寺之间', '青铜群雕，弥勒佛与百名孩童互动，寓意欢喜、包容、多子多福。', 120.095215, 31.429406, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:02:18', 1, '2026-05-08 20:14:07');

INSERT INTO `scenic_spot` VALUES (21, 4, '祥符禅寺', 'SCENIC_SPOT', 'LOCATION', 'LS-010', '灵山大佛基座之下，中轴核心', '唐代古刹，含大雄宝殿、钟楼、古井、千年银杏，是景区历史文化根基。', 120.093240, 31.429724, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:03:02', 1, '2026-05-08 20:14:37');

INSERT INTO `scenic_spot` VALUES (22, 4, '灵山大佛', 'SCENIC_SPOT', 'LOCATION', 'LS-011', '祥符禅寺北侧，秦履峰南侧', '高 88 米的露天青铜释迦牟尼立像，是整个灵山胜境的核心地标。', 120.091580, 31.431822, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:03:24', 1, '2026-05-08 20:14:48');

INSERT INTO `scenic_spot` VALUES (23, 4, '佛教文化博览馆', 'SCENIC_SPOT', 'LOCATION', 'LS-012', '灵山大佛座基内', '三层展馆，展示五方五佛、佛教四大名山、世界佛教发展史和万佛殿。', 120.092048, 31.431546, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:03:48', 1, '2026-05-08 20:15:09');

INSERT INTO `scenic_spot` VALUES (24, 4, '灵山梵宫', 'SCENIC_SPOT', 'LOCATION', 'LS-013', '灵山胜境西侧，香水海之畔', '大型佛教艺术建筑，被称为“东方卢浮宫”，内部有木雕、琉璃、油画等艺术作品。', 120.090317, 31.425852, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:04:13', 1, '2026-05-17 15:11:17');

INSERT INTO `scenic_spot` VALUES (25, 4, '五印坛城', 'SCENIC_SPOT', 'LOCATION', 'LS-014', '香水海中央湖心岛，梵宫南侧', '藏式建筑风格，展示藏传佛教文化，可转经、观景、体验藏香制作。', 120.091404, 31.425257, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 3, 0, 0, 1, '2026-05-08 20:04:36', 1, '2026-05-08 20:15:45');

INSERT INTO `scenic_spot` VALUES (26, 4, '曼飞龙塔', 'SCENIC_SPOT', 'LOCATION', 'LS-015', '五印坛城北侧，香水海北岸', '南传佛教风格白塔，与梵宫、五印坛城共同构成三大语系佛教建筑群。', 120.090582, 31.430322, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 1, NULL, 5, 0, 0, 1, '2026-05-08 20:04:56', 1, '2026-05-08 20:16:22');

INSERT INTO `scenic_spot` VALUES (27, 4, '无尽意斋', 'SCENIC_SPOT', 'LOCATION', 'LS-016', '祥符禅寺西北侧，灵山大佛左下方山林间', '赵朴初先生纪念馆，复刻北京四合院风格，展示书法、人文与禅茶文化。', 120.089400, 31.431406, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 1, 1, 1, 1, NULL, 7, 0, 0, 1, '2026-05-08 20:05:19', 1, '2026-05-17 15:11:25');

INSERT INTO `scenic_spot` VALUES (28, 4, '出入口1', 'ENTRANCE', 'ENTRANCE', 'crk01', '出入口', '出入口', 120.093728, 31.420224, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 0, NULL, 0, 0, 0, 1, '2026-05-08 20:16:58', NULL, '2026-05-08 20:16:58');

INSERT INTO `scenic_spot` VALUES (29, 4, '出入口2', 'ENTRANCE', 'ENTRANCE', 'crk2', '出入口', '出入口', 120.101235, 31.431289, 60, '8:00-16:00', NULL, NULL, NULL, NULL, 0, 1, 1, 0, NULL, 0, 0, 0, 1, '2026-05-08 20:17:24', 1, '2026-05-08 20:17:30');

INSERT INTO `spot_reservation_rule` VALUES (5, 4, 17, '09:00:00', '11:00:00', 100, '1,2,3,4,5,6,7', 7, 1, NULL, 1, '2026-05-09 13:00:46', NULL, '2026-05-09 13:00:46');

INSERT INTO `tour_route` VALUES (7, 3, '快速路线', 'official', '全部游客', 60, 0, '快速路线通过路线', NULL, 1, 0, NULL, '2026-05-08 19:35:18', NULL, '2026-05-08 19:35:18');

INSERT INTO `tour_route` VALUES (8, 4, '观光路线', 'official', '全部游客', 60, 0, NULL, NULL, 1, 0, NULL, '2026-05-08 20:35:44', NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_geo` VALUES (8, 7, 3, '{\n  \"type\": \"Feature\",\n  \"geometry\": {\n    \"type\": \"LineString\",\n    \"coordinates\": [\n      [\n        114.406977,\n        30.546781\n      ],\n      [\n        114.40932,\n        30.54495\n      ],\n      [\n        114.409702,\n        30.544243\n      ],\n      [\n        114.41052,\n        30.542727\n      ],\n      [\n        114.409918,\n        30.540766\n      ],\n      [\n        114.412642,\n        30.539181\n      ],\n      [\n        114.414898,\n        30.539902\n      ],\n      [\n        114.41603,\n        30.540361\n      ],\n      [\n        114.417319,\n        30.540107\n      ],\n      [\n        114.417505,\n        30.538449\n      ]\n    ]\n  },\n  \"properties\": {\n    \"routeId\": 7,\n    \"scenicAreaId\": 3,\n    \"routeName\": \"快速路线\",\n    \"generated\": true,\n    \"algorithm\": \"road-network-shortest-path\",\n    \"roadTypes\": [],\n    \"distanceMeters\": 1778.14\n  }\n}', 1, 1, '2026-05-08 19:35:25', '2026-05-08 19:35:25');

INSERT INTO `tour_route_geo` VALUES (9, 8, 4, '{\n  \"type\": \"Feature\",\n  \"geometry\": {\n    \"type\": \"LineString\",\n    \"coordinates\": [\n      [\n        120.093703,\n        31.420211\n      ],\n      [\n        120.095206,\n        31.420933\n      ],\n      [\n        120.094336,\n        31.423285\n      ],\n      [\n        120.097276,\n        31.422722\n      ],\n      [\n        120.097903,\n        31.421257\n      ],\n      [\n        120.09933,\n        31.421904\n      ],\n      [\n        120.098252,\n        31.422266\n      ],\n      [\n        120.09874,\n        31.421596\n      ],\n      [\n        120.097928,\n        31.422712\n      ],\n      [\n        120.097498,\n        31.423597\n      ],\n      [\n        120.096667,\n        31.424578\n      ],\n      [\n        120.09564,\n        31.426203\n      ],\n      [\n        120.095319,\n        31.426659\n      ],\n      [\n        120.09564,\n        31.426203\n      ],\n      [\n        120.094431,\n        31.42792\n      ],\n      [\n        120.09564,\n        31.426203\n      ],\n      [\n        120.094115,\n        31.428368\n      ],\n      [\n        120.091793,\n        31.431666\n      ],\n      [\n        120.094623,\n        31.429109\n      ],\n      [\n        120.0951,\n        31.428408\n      ],\n      [\n        120.096497,\n        31.429063\n      ],\n      [\n        120.09658,\n        31.431512\n      ],\n      [\n        120.097943,\n        31.431802\n      ],\n      [\n        120.098569,\n        31.429729\n      ],\n      [\n        120.099295,\n        31.428742\n      ],\n      [\n        120.100154,\n        31.4292\n      ],\n      [\n        120.099964,\n        31.431456\n      ],\n      [\n        120.101038,\n        31.43135\n      ]\n    ]\n  },\n  \"properties\": {\n    \"routeId\": 8,\n    \"scenicAreaId\": 4,\n    \"routeName\": \"观光路线\",\n    \"generated\": true,\n    \"algorithm\": \"road-network-shortest-path\",\n    \"roadTypes\": [],\n    \"distanceMeters\": 4969.22\n  }\n}', 1, 1, '2026-05-08 20:35:52', '2026-05-08 20:35:52');

INSERT INTO `tour_route_spot` VALUES (19, 7, 9, 1, NULL, 0, NULL, '2026-05-08 19:35:18');

INSERT INTO `tour_route_spot` VALUES (20, 7, 11, 2, NULL, 0, NULL, '2026-05-08 19:35:18');

INSERT INTO `tour_route_spot` VALUES (21, 7, 10, 3, NULL, 0, NULL, '2026-05-08 19:35:18');

INSERT INTO `tour_route_spot` VALUES (22, 8, 28, 0, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (23, 8, 12, 1, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (24, 8, 13, 2, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (25, 8, 14, 3, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (26, 8, 15, 4, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (27, 8, 16, 5, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (28, 8, 17, 6, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (29, 8, 18, 7, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (30, 8, 19, 8, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (31, 8, 22, 9, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (32, 8, 20, 10, NULL, 0, NULL, '2026-05-08 20:35:44');

INSERT INTO `tour_route_spot` VALUES (33, 8, 29, 11, NULL, 0, NULL, '2026-05-08 20:35:44');
