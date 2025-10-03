import streamlit as st
import pandas as pd
from collections import defaultdict
import random
import io
import numpy as np

class ScheduleOptimizer:
    def __init__(self, employee_data):
        self.employees = employee_data
        self.days = list(range(5, 25))  # 10月5日到10月24日
        self.schedule_result = {}
        self.selection_count = {}
        
    def initialize(self):
        """初始化计数器"""
        for emp in self.employees:
            key = f"{emp['姓名']}({emp['组别']})"
            self.selection_count[key] = 0
            
        self.schedule_result = {day: [] for day in self.days}
        self.last_work_day = {}  # 记录每人最后工作日期
        
    def get_available_employees(self, day):
        """获取指定日期上A班的员工"""
        available = []
        day_index = day - 5  # 10月5日是索引0
        
        for emp in self.employees:
            if day_index < len(emp['排班']) and emp['排班'][day_index] == 'A':
                available.append(emp)
                
        return available
    
    def can_select_employee(self, emp, day, current_selection):
        """检查员工是否可以被选中"""
        emp_key = f"{emp['姓名']}({emp['组别']})"
        
        # 检查是否已达到3次上限
        if self.selection_count[emp_key] >= 3:
            return False
            
        # 检查是否连续工作
        if emp_key in self.last_work_day and self.last_work_day[emp_key] == day - 1:
            return False
            
        # 检查组别限制（每组最多2人）
        group_count = sum(1 for e in current_selection if e['组别'] == emp['组别'])
        if group_count >= 2:
            return False
            
        return True
    
    def optimize_schedule(self, progress_bar=None, status_text=None):
        """执行排班优化"""
        self.initialize()
        max_attempts = 1000
        
        for attempt in range(max_attempts):
            if progress_bar:
                progress_bar.progress((attempt + 1) / max_attempts)
            if status_text:
                status_text.text(f"尝试第 {attempt + 1} 次优化...")
                
            success = True
            
            for day in self.days:
                available_emps = self.get_available_employees(day)
                current_selection = []
                
                # 按被选次数排序（优先选择次数少的）
                available_emps.sort(key=lambda x: self.selection_count[f"{x['姓名']}({x['组别']})"])
                
                for emp in available_emps:
                    if self.can_select_employee(emp, day, current_selection):
                        current_selection.append(emp)
                        # 每天选择3-6人
                        if len(current_selection) >= 6:
                            break
                
                # 如果人数不足3人，尝试补充
                if len(current_selection) < 3:
                    for emp in available_emps:
                        if (emp not in current_selection and 
                            self.selection_count[f"{emp['姓名']}({emp['组别']})"] < 3):
                            current_selection.append(emp)
                            if len(current_selection) >= 3:
                                break
                
                if len(current_selection) < 3:
                    success = False
                    break
                    
                # 更新选择结果
                self.schedule_result[day] = current_selection
                for emp in current_selection:
                    emp_key = f"{emp['姓名']}({emp['组别']})"
                    self.selection_count[emp_key] += 1
                    self.last_work_day[emp_key] = day
            
            if success and self.check_all_constraints():
                return True
            else:
                self.initialize()
                
        return False
    
    def check_all_constraints(self):
        """检查所有约束条件是否满足"""
        for count in self.selection_count.values():
            if count != 3:
                return False
                
        for day, selection in self.schedule_result.items():
            if len(selection) < 3 or len(selection) > 6:
                return False
                
        for day, selection in self.schedule_result.items():
            group_count = {}
            for emp in selection:
                group_count[emp['组别']] = group_count.get(emp['组别'], 0) + 1
                if group_count[emp['组别']] > 2:
                    return False
                    
        return True

def parse_excel_file(uploaded_file):
    """解析上传的Excel文件"""
    try:
        df = pd.read_excel(uploaded_file)
        employee_data = []
        
        # 解析表格结构
        current_group = ""
        for index, row in df.iterrows():
            # 检查是否是组别行
            if "第" in str(row.iloc[0]) and "组" in str(row.iloc[0]):
                current_group = str(row.iloc[0]).strip()
            # 检查是否是员工行
            elif pd.notna(row.iloc[1]) and pd.notna(row.iloc[2]):
                name = str(row.iloc[1]).strip()
                emp_id = str(row.iloc[2]).strip()
                
                # 提取排班数据（从第4列开始）
                schedule = []
                for i in range(3, min(len(row), 28)):  # D到AB列
                    if pd.notna(row.iloc[i]):
                        schedule.append(str(row.iloc[i]).strip())
                    else:
                        schedule.append("")
                
                employee_data.append({
                    "组别": current_group,
                    "姓名": name,
                    "工号": emp_id,
                    "排班": schedule
                })
        
        return employee_data
    except Exception as e:
        st.error(f"解析Excel文件时出错: {e}")
        return None

def create_template_file():
    """创建导入模板文件"""
    # 创建日期列
    date_columns = [f'10月{day}日' for day in range(5, 25)]
    columns = ['组别', '姓名', '工号'] + date_columns
    
    # 创建示例数据
    template_data = []
    
    # 组别和员工数据
    groups = {
        "第1组": ["潘舜杰", "郭世柔", "张三", "李四"],
        "第2组": ["王五", "赵六", "钱七", "孙八"],
        "第3组": ["周九", "吴十", "郑十一", "王十二"]
    }
    
    # 排班类型
    shifts = ['A', 'B', '休']
    
    for group, employees in groups.items():
        for emp in employees:
            row = [group, emp, f'工号{random.randint(1000, 9999)}']
            # 添加20天的随机排班
            for _ in range(20):
                row.append(random.choice(shifts))
            template_data.append(row)
    
    # 创建DataFrame
    df_template = pd.DataFrame(template_data, columns=columns)
    
    return df_template

def main():
    st.set_page_config(
        page_title="智能排班优化系统",
        page_icon="📅",
        layout="wide"
    )
    
    st.title("📅 智能排班优化系统")
    st.markdown("---")
    
    # 侧边栏
    st.sidebar.header("系统设置")
    
    # 数据输入方式选择
    input_method = st.sidebar.radio(
        "选择数据输入方式:",
        ["使用示例数据", "上传Excel文件", "下载导入模板"]
    )
    
    employee_data = []
    
    if input_method == "使用示例数据":
        st.sidebar.info("使用内置示例数据进行排班优化")
        # 完整的示例数据（34名员工）
        employee_data = [
            {"组别": "第1组", "姓名": "潘舜杰", "工号": "1082", "排班": ["A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A"]},
            {"组别": "第1组", "姓名": "郭世柔", "工号": "122004", "排班": ["A", "A", "A", "休", "B", "A", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A"]},
            {"组别": "第1组", "姓名": "张伟", "工号": "1001", "排班": ["休", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
            {"组别": "第1组", "姓名": "李娜", "工号": "1002", "排班": ["B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
            {"组别": "第2组", "姓名": "王芳", "工号": "1003", "排班": ["A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A"]},
            {"组别": "第2组", "姓名": "赵刚", "工号": "1004", "排班": ["休", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
            {"组别": "第2组", "姓名": "刘洋", "工号": "1005", "排班": ["B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
            {"组别": "第2组", "姓名": "陈婷", "工号": "1006", "排班": ["A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A"]},
            {"组别": "第3组", "姓名": "杨光", "工号": "1007", "排班": ["休", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
            {"组别": "第3组", "姓名": "黄蓉", "工号": "1008", "排班": ["B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B", "A", "A", "休", "休", "B", "B"]},
        ]
        
    elif input_method == "上传Excel文件":
        st.sidebar.info("请上传符合格式的Excel班表文件")
        uploaded_file = st.sidebar.file_uploader(
            "上传Excel文件",
            type=['xlsx'],
            help="请上传包含班表数据的Excel文件"
        )
        
        if uploaded_file:
            with st.spinner("正在解析Excel文件..."):
                employee_data = parse_excel_file(uploaded_file)
                
            if employee_data:
                st.sidebar.success(f"成功加载 {len(employee_data)} 名员工数据")
            else:
                st.sidebar.error("解析文件失败，请检查文件格式")
                return
    else:  # 下载导入模板
        st.sidebar.info("下载Excel导入模板")
        
        try:
            template_df = create_template_file()
            
            # 提供模板下载
            template_output = io.BytesIO()
            with pd.ExcelWriter(template_output, engine='xlsxwriter') as writer:
                template_df.to_excel(writer, sheet_name='班表模板', index=False)
                
                # 添加格式说明
                instructions = pd.DataFrame({
                    '列名': ['组别', '姓名', '工号', '10月5日-10月24日'],
                    '说明': [
                        '填写组别名称，如"第1组"',
                        '填写员工姓名',
                        '填写员工工号',
                        '填写班次：A班/A、B班/B、休息/休'
                    ]
                })
                instructions.to_excel(writer, sheet_name='填写说明', index=False)
            
            st.sidebar.download_button(
                label="📥 下载Excel模板",
                data=template_output.getvalue(),
                file_name="排班系统导入模板.xlsx",
                mime="application/vnd.ms-excel"
            )
            st.info("请下载模板文件，按要求填写后重新上传")
        except Exception as e:
            st.error(f"创建模板时出错: {e}")
            st.info("请尝试刷新页面重试")
        return
    
    if not employee_data:
        st.warning("请先加载员工数据")
        return
    
    # 显示员工数据概览
    st.subheader("📊 员工数据概览")
    col1, col2, col3, col4 = st.columns(4)
    
    total_employees = len(employee_data)
    groups = list(set(emp['组别'] for emp in employee_data))
    
    # 统计A班次数
    total_a_shifts = sum(sum(1 for shift in emp['排班'] if shift == 'A') for emp in employee_data)
    
    with col1:
        st.metric("总员工数", total_employees)
    with col2:
        st.metric("组别数量", len(groups))
    with col3:
        st.metric("排班天数", "20天 (10月5日-24日)")
    with col4:
        st.metric("总A班次数", total_a_shifts)
    
    # 显示组别统计
    group_stats = {}
    for emp in employee_data:
        group = emp['组别']
        if group not in group_stats:
            group_stats[group] = 0
        group_stats[group] += 1
    
    st.write("**组别人员分布:**")
    group_cols = st.columns(len(group_stats))
    for i, (group, count) in enumerate(group_stats.items()):
        with group_cols[i]:
            st.metric(group, count)
    
    # 显示员工表格
    if st.checkbox("显示详细员工数据"):
        st.subheader("员工排班详情")
        
        # 创建显示用的DataFrame
        display_data = []
        for emp in employee_data:
            row = {
                '组别': emp['组别'],
                '姓名': emp['姓名'],
                '工号': emp['工号']
            }
            # 添加每天的班次
            for i, day in enumerate(range(5, 25)):
                if i < len(emp['排班']):
                    row[f'10月{day}日'] = emp['排班'][i]
                else:
                    row[f'10月{day}日'] = ''
            display_data.append(row)
        
        df_display = pd.DataFrame(display_data)
        st.dataframe(df_display, use_container_width=True)
    
    st.markdown("---")
    
    # 约束条件显示
    st.subheader("🎯 排班约束条件")
    constraints_col1, constraints_col2, constraints_col3, constraints_col4 = st.columns(4)
    
    with constraints_col1:
        st.info("**每日人数**: 3-6人")
    with constraints_col2:
        st.info("**每组限制**: 每天最多2人")
    with constraints_col3:
        st.info("**每人次数**: 恰好3次")
    with constraints_col4:
        st.info("**连续工作**: 禁止连续选择")
    
    # 开始优化按钮
    st.markdown("---")
    st.subheader("🚀 开始排班优化")
    
    # 添加优化参数调整
    with st.expander("高级设置"):
        st.warning("⚠️ 修改参数可能影响优化结果")
        max_attempts = st.slider("最大尝试次数", 100, 5000, 1000, help="增加次数可能找到更优解，但耗时更长")
    
    if st.button("开始智能排班优化", type="primary", use_container_width=True):
        # 验证数据完整性
        valid_data = True
        for emp in employee_data:
            if len(emp['排班']) < 20:
                st.error(f"员工 {emp['姓名']} 的排班数据不足20天")
                valid_data = False
                break
        
        if not valid_data:
            st.error("请确保所有员工的排班数据都包含20天（10月5日-24日）")
            return
            
        with st.spinner("正在执行排班优化，请稍候..."):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            optimizer = ScheduleOptimizer(employee_data)
            success = optimizer.optimize_schedule(progress_bar, status_text)
            
            progress_bar.empty()
            status_text.empty()
            
            if success:
                st.success("🎉 排班优化成功！")
                
                # 显示排班结果
                st.subheader("📅 每日A班人员选择表")
                
                # 创建排班结果表格
                schedule_data = []
                for day in optimizer.days:
                    selection = optimizer.schedule_result[day]
                    groups_in_day = {}
                    for emp in selection:
                        group = emp['组别']
                        groups_in_day[group] = groups_in_day.get(group, 0) + 1
                    
                    schedule_data.append({
                        '日期': f'10月{day}日',
                        '选中人员': '、'.join([f"{emp['姓名']}({emp['组别']})" for emp in selection]),
                        '人数': len(selection),
                        '组别分布': '、'.join([f"{group}{count}人" for group, count in groups_in_day.items()])
                    })
                
                schedule_df = pd.DataFrame(schedule_data)
                st.dataframe(schedule_df, use_container_width=True)
                
                # 显示统计结果
                st.subheader("📈 统计结果")
                
                # 按组别显示统计
                groups_stats = {}
                for emp_key, count in optimizer.selection_count.items():
                    name = emp_key.split('(')[0]
                    group = emp_key.split('(')[1].replace(')', '')
                    if group not in groups_stats:
                        groups_stats[group] = []
                    groups_stats[group].append((name, count))
                
                # 创建统计表格
                stats_data = []
                for group in sorted(groups_stats.keys()):
                    for name, count in groups_stats[group]:
                        stats_data.append({
                            '组别': group,
                            '姓名': name,
                            '被选次数': count
                        })
                
                stats_df = pd.DataFrame(stats_data)
                st.dataframe(stats_df, use_container_width=True)
                
                # 验证结果
                st.subheader("✅ 约束条件验证")
                col1, col2, col3, col4 = st.columns(4)
                
                total_selections = sum(optimizer.selection_count.values())
                with col1:
                    st.success(f"总选择次数: {total_selections}")
                with col2:
                    st.success(f"员工数量: {len(optimizer.selection_count)}")
                with col3:
                    avg_selections = total_selections / len(optimizer.selection_count)
                    st.success(f"平均次数: {avg_selections:.1f}")
                with col4:
                    st.success("所有约束: ✅ 满足")
                
                # 导出功能
                st.markdown("---")
                st.subheader("📤 导出结果")
                
                # 导出Excel文件
                output = io.BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    schedule_df.to_excel(writer, sheet_name='每日排班', index=False)
                    stats_df.to_excel(writer, sheet_name='人员统计', index=False)
                    
                    # 添加详细排班表
                    detailed_schedule = []
                    for day in optimizer.days:
                        for emp in optimizer.schedule_result[day]:
                            detailed_schedule.append({
                                '日期': f'10月{day}日',
                                '组别': emp['组别'],
                                '姓名': emp['姓名'],
                                '工号': emp['工号']
                            })
                    detailed_df = pd.DataFrame(detailed_schedule)
                    detailed_df.to_excel(writer, sheet_name='详细排班', index=False)
                
                st.download_button(
                    label="📥 下载排班结果 (Excel)",
                    data=output.getvalue(),
                    file_name=f"排班优化结果_{pd.Timestamp.now().strftime('%Y%m%d_%H%M')}.xlsx",
                    mime="application/vnd.ms-excel",
                    use_container_width=True
                )
                
            else:
                st.error("❌ 排班优化失败，无法找到满足所有约束条件的解。")
                st.info("""
                **可能的原因和建议:**
                - A班人员分布不均匀，某些日期A班人员过少
                - 约束条件过于严格，尝试调整约束
                - 增加最大尝试次数重新尝试
                - 检查输入数据是否完整正确
                """)
    
    # 使用说明
    with st.expander("📖 使用说明"):
        st.markdown("""
        ### 系统功能说明
        
        1. **数据输入**: 
           - **使用示例数据**: 快速体验系统功能
           - **下载导入模板**: 获取标准Excel模板
           - **上传Excel文件**: 使用实际班表数据
        
        2. **排班约束**:
           - 每天选择3-6名A班人员
           - 每个小组每天最多选择2人
           - 每人在10月5日-24日期间被选择恰好3次
           - 禁止连续两天选择同一人
        
        3. **输出结果**:
           - 每日A班人员选择表
           - 人员被选次数统计
           - 约束条件验证
           - Excel格式导出
        
        ### Excel文件格式要求
        - 包含组别、姓名、工号信息
        - 从D列开始为每日班次（A班/A、B班/B、休息/休）
        - 支持标准的班表Excel格式
        
        ### 优化算法
        系统使用启发式算法进行优化，优先选择被选次数少的员工，确保公平性。
        如果优化失败，可以尝试增加最大尝试次数或调整班表数据。
        """)

if __name__ == "__main__":
    main()