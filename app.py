import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

# ==========================================
# 0. 网页基本设置
# ==========================================
# 设置网页标题和布局（宽屏模式）
st.set_page_config(page_title="综合受弯破坏模拟系统", layout="wide")

# 修复 Matplotlib 中文乱码与负号显示问题

import matplotlib.font_manager as font_manager
import os

# 动态加载当前目录下的中文字体文件
font_path = "SimHei.ttf"
if os.path.exists(font_path):
    font_manager.fontManager.addfont(font_path)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=font_path).get_name()

plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题

# ==========================================
# 1. 核心业务逻辑与参数
# ==========================================
# 梁截面基本参数 (这里也可以做成网页左侧的输入框，目前保持你的默认值)
b = 250.0   # 截面宽度 (mm)
h = 500.0   # 截面总高度 (mm)
h0 = 450.0  # 有效高度 (mm)
ecu = 0.0033  # 混凝土极限压应变

def get_mode(rho):
    """获取当前的破坏形态文字及对应的状态颜色"""
    if rho < 0.2:
        return "少筋破坏 (极脆)", 'gray', 'secondary' # Streamlit 的颜色标签
    elif rho <= 1.5:
        return "适筋破坏 (延性)", 'green', 'success'
    else:
        return "超筋破坏 (脆性)", 'red', 'error'

# ==========================================
# 2. 核心绘图函数 (移除了清理逻辑，因为网页每次是重新绘图)
# ==========================================
def draw_section(rho, ax):
    """绘制截面配筋图"""
    rect = Rectangle((0, 0), b, h, linewidth=2, edgecolor='black', facecolor='#e0e0e0')
    ax.add_patch(rect)

    As = (rho / 100.0) * b * h0
    num_bars = 3
    area_per_bar = As / num_bars
    radius = np.sqrt(area_per_bar / np.pi)

    spacing = b / (num_bars + 1)
    for i in range(1, num_bars + 1):
        x_pos = i * spacing
        y_pos = h0
        circle = Circle((x_pos, y_pos), radius, color='#b22222', zorder=3)
        ax.add_patch(circle)

    ax.set_xlim(-50, b + 50)
    ax.set_ylim(-50, h + 50)
    ax.set_aspect('equal')
    ax.set_title('截面配筋动态图', fontsize=14)
    ax.set_xlabel('宽 b (mm)')
    ax.set_ylabel('高 h (mm)')
    ax.invert_yaxis()

def draw_strain(rho, ax):
    """绘制中和轴与应变图"""
    x = (rho / 3.0) * (0.8 * h0) + 0.1 * h0
    es = ecu * (h0 - x) / x

    strains = [-ecu, 0, es]
    depths = [0, x, h0]

    ax.plot(strains, depths, 'b-o', lw=2)
    ax.axvline(0, color='k', linestyle='-', lw=1)
    ax.axhline(x, color='r', linestyle='--', label=f'中和轴 (x={x:.1f}mm)')
    ax.axhline(h0, color='gray', linestyle=':', label='有效高度 h0')

    ax.set_xlim(-0.005, max(0.015, es * 1.2))
    ax.set_ylim(-50, h + 50)
    ax.invert_yaxis()
    ax.set_title('中和轴变化', fontsize=14)
    ax.set_xlabel(r'应变 $\epsilon$')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)

def draw_curve(rho, ax):
    """绘制荷载-挠度曲线"""
    P_cr = 20.0; d_cr = 2.0
    mode_text, color, _ = get_mode(rho)

    if rho < 0.2:
        ds, Ps = [0, d_cr, d_cr + 0.5], [0, P_cr, P_cr * 1.05]
    else:
        P_y = P_cr + rho * 40.0
        d_y = d_cr + rho * 2.0
        if rho <= 1.5:
            P_u = P_y * 1.15
            d_u = d_y + (1.5 - rho) * 20.0 + 10.0
            ds, Ps = [0, d_cr, d_y, d_u], [0, P_cr, P_y, P_u]
        else:
            P_max = P_cr + 1.5 * 40.0 + (rho - 1.5) * 15.0
            P_u = P_max
            d_u = d_y + 1.5
            ds, Ps = [0, d_cr, d_y, d_u], [0, P_cr, P_max, P_u]

    ax.plot(ds, Ps, color=color, marker='o', lw=2)
    ax.set_xlim(0, 40)
    ax.set_ylim(0, 200)
    ax.set_title('荷载-挠度曲线', fontsize=14)
    ax.set_xlabel('跨中挠度 (mm)')
    ax.set_ylabel('荷载 (kN)')
    ax.grid(True, alpha=0.3)


# ==========================================
# 3. 构建网页界面
# ==========================================
# 顶部标题
st.title("🏗️ Dr.张德朋 - 综合受弯破坏模拟系统")
st.markdown("---")

# 在左侧边栏添加控制面板
st.sidebar.header("⚙️ 参数控制面板")
rho = st.sidebar.slider(
    label='纵向配筋率水平 ρ (%)',
    min_value=0.1,
    max_value=3.0,
    value=1.0,
    step=0.1
)

# 计算当前状态的数据
As = (rho / 100.0) * b * h0
mode_text, color, st_status = get_mode(rho)

# 在侧边栏显示计算结果面板
st.sidebar.markdown("### 📊 当前状态")
st.sidebar.markdown(f"**钢筋总面积 $A_s$**: {As:.0f} $mm^2$")

# 使用 Streamlit 原生的状态提示框来显示破坏形态
if st_status == 'success':
    st.sidebar.success(f"**预测破坏形态**:\n\n{mode_text}")
elif st_status == 'error':
    st.sidebar.error(f"**预测破坏形态**:\n\n{mode_text}")
else:
    st.sidebar.info(f"**预测破坏形态**:\n\n{mode_text}")

st.sidebar.markdown("---")
st.sidebar.caption("💡 拖动上方滑块，右侧图表将实时更新。")

# ==========================================
# 4. 图表布局与渲染
# ==========================================
# 使用 Streamlit 的 columns 将页面分为三列并排显示
col1, col2, col3 = st.columns(3)

# 第 1 列：截面配筋图
with col1:
    fig1, ax1 = plt.subplots(figsize=(4, 5))
    draw_section(rho, ax1)
    st.pyplot(fig1)

# 第 2 列：应变图
with col2:
    fig2, ax2 = plt.subplots(figsize=(4, 5))
    draw_strain(rho, ax2)
    st.pyplot(fig2)

# 第 3 列：荷载-挠度曲线
with col3:
    fig3, ax3 = plt.subplots(figsize=(4, 5))
    draw_curve(rho, ax3)
    st.pyplot(fig3)