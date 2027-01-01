# Power BI 报表：Olist Ecommerce Performance

**[在线查看交互报表](https://app.powerbi.com/view?r=eyJrIjoiYThjNjY1MWMtMzcwYS00YmMyLTg5ZWYtODMwMzhhN2ViMTI0IiwidCI6IjFkNTUyY2EyLTQwMDAtNDc4OC1iOGMyLWM1ZDhmNTljNGQzNCIsImMiOjEwfQ%3D%3D&pageName=7798e14abb38e120a000)**（无需登录）

![Power BI 经营概览](../docs/images/overview.png)

报表已在 Power BI 网页版创建并公开发布，共四页：Overview、Product Sales、Seller Performance、Regional Logistics。
使用 ECOMMERCE.MARTS 的四张维度表和两张事实表。
2018 年 1 月快照的 8 项总量指标，以及一个抽样卖家的指标，均与 Snowflake 查询结果一致，核对 SQL 见 [reconciliation.sql](reconciliation.sql)。

- **实际数据路径**：MARTS 六表导出为 Excel，经 Azure Blob 只读 SAS 链接导入。这是静态副本，不会自动刷新。
- **Snowflake 直连**：在网页版未能保存凭据，因此没有采用。下文第二步保留了直连方法，供环境支持时使用。
- **本目录内容**：[DAX 指标](measures.dax)和[对账 SQL](reconciliation.sql)。仓库不含 .pbix 文件。

以下是从头复现报表的步骤。

## 第一步：账户

打开 https://app.powerbi.com/，使用工作或学校 Microsoft 账户。
个人 Gmail / Outlook.com 账户通常不能直接注册 Power BI Service。
先尝试自己的学校账户；如组织禁止自助注册，需要联系组织管理员。

如果只有个人邮箱，微软官方提供通过 Microsoft 365 试用创建工作账户/租户的路线。
微软该注册指引明确要求信用卡，若不准备购买，需要在试用期结束前取消；地区和计划以实际注册页为准。
没有完成这一步前，不必为项目购买 Power BI Pro 或启动额外容量。

官方注册说明：https://learn.microsoft.com/en-us/power-bi/fundamentals/service-self-service-signup-for-power-bi

登录后，确认能够进入一个自己有编辑权限的 Workspace / My workspace。
网页语义模型编辑功能、连接器及共享功能取决于账户权限、租户设置与许可，不保证免费账户具备全部能力。

## 第二步：接入数据（环境支持时可直连 Snowflake）

进入创建语义模型 / Get data 的入口，搜索 Snowflake。
先使用 Import 模式，让 Power BI 导入当前小型月度快照；暂不使用 DirectQuery。

| 参数 | 本项目填写方式 |
|---|---|
| Server | 根目录 .env 中 SNOWFLAKE_ACCOUNT 加 `.snowflakecomputing.com`，不含 https:// |
| Warehouse | ECOMMERCE_WH |
| Role | 当前学习项目已授权角色 SYSADMIN；真实共享应用后续应改为只读角色 |
| Database | ECOMMERCE |
| Schema | MARTS |
| User | 根目录 .env 中已成功连接的 SNOWFLAKE_USER |

认证先查看当前入口提供哪些选项。KeyPair 在支持的场景可用，但 Dataflows Gen1 不支持此认证。
Mac 本地的 `secrets/snowflake.p8` 路径不是云端凭据：Power BI 服务不能直接读取这个路径。
如果支持 KeyPair，按界面规定配置密钥/证书；不要把 .pub 公钥误当成私钥凭据。
如果界面只有 Microsoft Account，通常还需要 Snowflake 的 Entra ID 集成，不能直接使用 Snowflake 登录名替代。
先确认当前入口与权限，不要为了登录而降低认证要求或随意改变已有用户配置。

在 Navigator 中选择六张表，并加载到**同一个语义模型**：

```text
dim_customer
dim_product
dim_seller
dim_date
fct_order_items
fct_order_delivery
```

为便于直接使用 measures.dax，把 Power Query 的查询/模型表名改为上述小写名字，并将列名也转为小写。
可在 Power Query 高级编辑器的已有查询最后一步添加：

```powerquery
Table.TransformColumnNames(上一步的步骤名, Text.Lower)
```

将 `上一步的步骤名` 替换成真实步骤引用，不要原样粘贴。列名也可在界面逐个重命名。

连接器说明：https://learn.microsoft.com/en-us/power-query/connectors/snowflake
网页建模说明：https://learn.microsoft.com/en-us/power-bi/transform-model/service-edit-data-models

## 无法直连时：六表文件导入

本项目的报表采用文件导入。在已完成 dbt build 后运行：

```bash
.venv/bin/python -m extract.export_powerbi
```

生成 data/powerbi/<时间戳>/ 下六张原粒度 CSV 和行数 manifest。
这是事实/维度的完整导出，不是预聚合结果。

在同一次 Power Query 获取数据过程中，或同一个语义模型编辑入口中添加六个 CSV 查询。
CSV 上传/多文件添加入口因租户而异，必须确认最后是在**一个模型**里看到六张表。
不要把每张 CSV 各自做成一个互不关联的语义模型。
也可以把六个 CSV 存入自己有权访问的 OneDrive/SharePoint 后用相应连接器获取。
如果当前网页不支持添加多表模型，需要管理员提供相应能力，或使用 Windows 的 Power BI Desktop 建模。
CSV 本地上传是静态副本，重新导出不会自动刷新 Power BI 中的副本。

无论选择哪条路线，导入/刷新时不要同时运行加载或 dbt build，避免读到不同版本的表。

## 第三步：检查类型

| 字段 | Power BI 类型 |
|---|---|
| 所有 ID、zip_code_prefix、order_status、品类与地区 | Text |
| date_key、purchase_date_key、delivery_date_key、estimated_date_key | Date |
| 订单时间戳 | Date/Time，不擅自转换到 UTC |
| item_value_brl、freight_value_brl、item_total_brl | Fixed decimal number；显示货币 BRL |
| delivery_days | Decimal number |
| is_late、has_valid_delivery、is_weekend | True/False；保留 NULL |
| order_item_id、year、month、weekday、days_late | Whole number |

不能把未知 is_late 的空值填成 False，这会把未交付订单误算为准时。
所有 ID 均保持 Text；不要因 ID 看起来像数字而转为整数，邮编前导零也要保留。

## 第四步：建立六条关系

全部是 Active、One-to-many、单向从维度筛选事实。
删除或停用自动检测生成的冲突关系，避免多对多和双向筛选。

| One 端 | Many 端 |
|---|---|
| dim_customer[customer_id] | fct_order_items[customer_id] |
| dim_customer[customer_id] | fct_order_delivery[customer_id] |
| dim_date[date_key] | fct_order_items[purchase_date_key] |
| dim_date[date_key] | fct_order_delivery[purchase_date_key] |
| dim_product[product_id] | fct_order_items[product_id] |
| dim_seller[seller_id] | fct_order_items[seller_id] |

不要在两个事实表之间建立双向关系。
第一版只启用购买日期关系；交付日期与预计日期先保留为列。
当前 dim_date 是源业务日期集合，不保证连续，暂不启用要求连续日历的时间智能功能。

## 第五步：逐个新建 DAX 度量值

打开 measures.dax，将每个 `名称 = 表达式` 分别添加为一个 New measure。
文件不是可以整份导入的脚本，不要一次粘贴所有度量值。
若界面要求本地化分号分隔符，按编辑器提示将函数参数逗号调整为分号。
比率设置 Percentage，金额设置 BRL，交付天数保留一到两位小数。

Orders / Late Rate 等订单指标只受关联到订单事实的日期、客户等筛选影响。
商品和卖家只关联明细事实，所以卖家履约页使用 Seller Orders / Seller Late Rate 等专用指标。
这些专用指标用 TREATAS 将不重复订单号传递到交付事实，无须改变模型筛选方向。
多卖家订单会参与多个卖家指标，不能把各卖家订单数相加当全站订单数，也不能将延迟直接归责卖家。

## 第六步：制作四页报表

1. 经营概览：Orders、Delivered Item Value BRL、Late Rate、Average Delivery Days 卡片；dim_date[date_key] 为趋势轴和日期切片器。
2. 商品销售：dim_product[product_category_name] 为条形图轴；Delivered Item Value BRL 为值；可加商品品类、卖家地区筛选。
3. 卖家履约：dim_seller[seller_id]、Seller Orders、Seller Eligible Delivery Orders、Seller Late Orders、Seller Late Rate；设置可评估订单数至少 10 的视觉对象筛选。
4. 地区运费：dim_customer[customer_state] 为轴，Delivered Freight BRL、Freight to Item Ratio 为值。

页面标题写明历史购买月份、金额 BRL、数据源 Olist。商品金额不含运费、退款与费用，不命名为利润或平台净收入。

## 第七步：对账与验收

运行 reconciliation.sql，与不带切片器的 Power BI 卡片逐项比较。
再选一个日期，检查 SQL 同样按 purchase_date_key 筛选后的结果。
选择一个卖家，用 reconciliation.sql 中的卖家抽样查询核对专用指标。

验收内容：六张表、六条正确关系、DAX 度量值、至少两种切片器、四页报表、金额和订单数对账。
先保存个人工作区中的报表。对外共享需要检查许可证和组织策略，不承诺免费账户能够任意分享。
不要把账户 .env、私钥或原始数据直接放进公开仓库。

已知限制：网页版的新版卡片无法设置显示单位，订单总数 7,269 显示为 7K。
