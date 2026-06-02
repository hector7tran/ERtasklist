import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import altair as alt
from streamlit_gsheets import GSheetsConnection

# --- CẤU HÌNH HỆ THỐNG MÃ NGUỒN ---
EMPLOYEES = ["Duy", "Tấn", "Long", "Quân", "Thiện", "Duyên", "Thảo", "Hòa"]
STATUS_OPTIONS = ["🔴 Not yet", "🟡 On progress", "🟢 Done"]
DAILY_LIMIT = 8.8
WEEKLY_LIMIT = 44.0
ROWS_PER_PAGE = 50

st.set_page_config(page_title="Hệ Thống Quản Lý Hiệu Suất Team Pro", layout="wide", page_icon="🏛️")

# --- KẾT NỐI GOOGLE SHEETS BIẾN THÀNH DATABASE CHÍNH ---
conn = st.connection("gsheets", type=GSheetsConnection)

def load_cloud_data():
    try:
        df = conn.read(ttl=0)
        if df is None or df.empty:
            return pd.DataFrame(columns=["Ngày", "Nhân Viên", "Công Việc", "Số Giờ", "Trạng Thái", "Lý Do OT", "Timestamp"])
        
        # SỬA LỖI: Tự động dọn dẹp khoảng trắng thừa ở đầu/cuối tên cột do gõ nhầm trên Google Sheets
        df.columns = df.columns.str.strip()
        
        # SỬA LỖI: Tự động chuẩn hóa lỗi viết hoa/viết thường của tiêu đề cột từ Google Sheets
        rename_dict = {
            "nhân viên": "Nhân Viên", "Nhân viên": "Nhân Viên",
            "ngày": "Ngày", "Ngày": "Ngày",
            "số giờ": "Số Giờ", "Số giờ": "Số Giờ",
            "công việc": "Công Việc", "Công việc": "Công Việc",
            "trạng thái": "Trạng Thái", "Trạng thái": "Trạng Thái",
            "lý do ot": "Lý Do OT", "Lý do ot": "Lý Do OT", "Lý do OT": "Lý Do OT", "Lý Do Ot": "Lý Do OT"
        }
        df = df.rename(columns=rename_dict)
        return df
    except:
        return pd.DataFrame(columns=["Ngày", "Nhân Viên", "Công Việc", "Số Giờ", "Trạng Thái", "Lý Do OT", "Timestamp"])

# Khởi tạo dữ liệu từ Cloud
raw_data = load_cloud_data()

# Bảo vệ hệ thống: Tự động bù đắp các cột nếu file Google Sheets bị thiếu cấu trúc
for col in ["Ngày", "Nhân Viên", "Công Việc", "Số Giờ", "Trạng Thái", "Lý Do OT", "Timestamp"]:
    if col not in raw_data.columns:
        raw_data[col] = 0.0 if col == "Số Giờ" else ""

# Chuẩn hóa hiển thị trạng thái màu sắc
if not raw_data.empty:
    raw_data['Trạng Thái'] = raw_data['Trạng Thái'].replace({
        "Not yet": "🔴 Not yet", "On progress": "🟡 On progress", "Done": "🟢 Done",
        "🔴 Not yet": "🔴 Not yet", "🟡 On progress": "🟡 On progress", "🟢 Done": "🟢 Done"
    })

st.session_state.data = raw_data

# Giao diện chính
st.markdown("<h1 style='text-align: center; color: #1E3A8A;'>🏛️ HỆ THỐNG QUẢN LÝ TÁC VỤ ER P</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; font-size: 14pt;'>Dữ liệu đồng bộ trực tiếp với hệ thống Google Sheets</p>", unsafe_allow_html=True)
st.divider()

tab_reg, tab_stats = st.tabs(["📝 ĐĂNG KÝ TASK MỚI", "📊 TRUNG TÂM THỐNG KÊ & QUẢN TRỊ"])

# --- TAB 1: ĐĂNG KÝ TASK ---
with tab_reg:
    st.subheader("✏️ Tạo Biểu Mẫu Công Việc Hàng Ngày")
    with st.form("registration_form", clear_on_submit=True):
        col1, col2, col3 = st.columns([2, 4, 2])
        with col1: name = st.selectbox("👤 Chọn nhân viên *", EMPLOYEES)
        with col2: task_name = st.text_input("💼 Tên nội dung công việc thực hiện *")
        with col3: hours = st.number_input("⏱️ Số giờ thực hiện", min_value=0.1, max_value=24.0, value=DAILY_LIMIT, step=0.1)
        
        ot_reason = ""
        if hours > DAILY_LIMIT:
            st.markdown(f"<span style='color:red;'>⚠️ <b>Phát hiện Overtime (> {DAILY_LIMIT}h):</b> Yêu cầu giải trình lý do.</span>", unsafe_allow_html=True)
            ot_reason = st.text_input("💬 Lý do làm thêm giờ *")
            
        submitted = st.form_submit_button("🚀 GỬI ĐĂNG KÝ HỆ THỐNG", use_container_width=True)
        
        if submitted:
            if not task_name.strip(): st.error("❌ Vui lòng điền tên công việc!")
            elif hours > DAILY_LIMIT and not ot_reason.strip(): st.error("❌ Bạn cần nhập lý do Overtime!")
            else:
                new_entry = pd.DataFrame([{
                    "Ngày": datetime.now().strftime("%Y-%m-%d"),
                    "Nhân Viên": name,
                    "Công Việc": task_name,
                    "Số Giờ": hours,
                    "Trạng Thái": "🔴 Not yet",
                    "Lý Do OT": ot_reason if hours > DAILY_LIMIT else "N/A",
                    "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }])
                updated_df = pd.concat([st.session_state.data, new_entry], ignore_index=True)
                conn.update(data=updated_df)
                st.success(f"🎉 Đã ghi nhận thành công công việc của {name}!")
                st.rerun()

# --- TAB 2: THỐNG KÊ & QUẢN LÝ ---
with tab_stats:
    exp_filter = st.expander("🔍 Bộ Lọc Tìm Kiếm Nâng Cao", expanded=True)
    with exp_filter:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1: f_emp = st.multiselect("👤 Lọc theo Nhân viên", ["Tất cả"] + EMPLOYEES, default="Tất cả")
        with col_f2: f_status = st.multiselect("🎯 Lọc theo Trạng thái", ["Tất cả"] + STATUS_OPTIONS, default="Tất cả")
        with col_f3: f_date = st.date_input("📅 Lọc theo Ngày", value=None)

    df_master = st.session_state.data.copy()
    
    if not df_master.empty:
        df_master = df_master.sort_values(by="Timestamp", ascending=False)
        filtered_df = df_master.copy()
        
        if f_emp and "Tất cả" not in f_emp: filtered_df = filtered_df[filtered_df['Nhân Viên'].isin(f_emp)]
        if f_status and "Tất cả" not in f_status: filtered_df = filtered_df[filtered_df['Trạng Thái'].isin(f_status)]
        if f_date: filtered_df = filtered_df[filtered_df['Ngày'] == f_date.strftime("%Y-%m-%d")]

        st.subheader("🎯 Bảng Dữ Liệu Tác Vụ Toàn Đội")
        st.caption("💡 HƯỚNG DẪN PC: Click đúp vào ô để SỬA trực tiếp. Click chọn đầu dòng rồi bấm phím 'Delete' trên bàn phím để XÓA task.")

        total_rows = len(filtered_df)
        total_pages = max(1, int(np.ceil(total_rows / ROWS_PER_PAGE)))
        col_p1, col_p2, _ = st.columns([2, 2, 6])
        with col_p1: current_page = st.number_input(f"Trang (1 - {total_pages})", min_value=1, max_value=total_pages, value=1)
        with col_p2: st.markdown(f"<p style='padding-top:25px;'>Tổng số dòng: <b>{total_rows}</b></p>", unsafe_allow_html=True)
        
        start_idx = (current_page - 1) * ROWS_PER_PAGE
        page_df = filtered_df.iloc[start_idx:start_idx + ROWS_PER_PAGE]
        
        edited_page_df = st.data_editor(
            page_df,
            column_config={
                "Trạng Thái": st.column_config.SelectboxColumn(options=STATUS_OPTIONS, required=True),
                "Số Giờ": st.column_config.NumberColumn(format="%.1f h"),
                "Ngày": st.column_config.TextColumn(disabled=True),
                "Nhân Viên": st.column_config.TextColumn(disabled=True),
                "Timestamp": st.column_config.DatetimeColumn(disabled=True)
            },
            disabled=["Ngày", "Nhân Viên", "Timestamp"],
            num_rows="dynamic",
            use_container_width=True,
            key="cloud_data_editor"
        )
        
        if st.button("💾 Xác Nhận Lưu Mọi Thay Đổi (Cập Nhật / Xóa Dòng Task)", type="primary", use_container_width=True):
            deleted_indices = page_df.index.difference(edited_page_df.index)
            df_master = df_master.drop(deleted_indices)
            valid_edited = edited_page_df.dropna(subset=["Nhân Viên"])
            df_master.loc[valid_edited.index, valid_edited.columns] = valid_edited
            conn.update(data=df_master)
            st.toast("Hệ thống đám mây đã đồng bộ hóa dữ liệu!", icon="✅")
            st.rerun()
            
    else:
        st.info("Chưa có dữ liệu tác vụ nào trên hệ thống.")

    # --- ĐỒ THỊ & CHAT REPORT (ĐÃ ĐƯỢC FIX LỖI PHÒNG VỆ DỮ LIỆU RỖNG) ---
    st.divider()
    st.subheader("📊 Báo Cáo Hiệu Suất Vận Hành")
    col_cl, col_cr = st.columns(2)
    
    with col_cl:
        st.markdown("### 📅 Giờ Làm Việc Theo Ngày")
        an_date = st.date_input("Chọn ngày kiểm tra", value=datetime.now())
        
        # SỬA LỖI: Kiểm tra dữ liệu an toàn trước khi chạy Groupby
        day_data = df_master[df_master['Ngày'] == an_date.strftime("%Y-%m-%d")] if not df_master.empty else pd.DataFrame()
        if not day_data.empty and 'Nhân Viên' in day_data.columns and 'Số Giờ' in day_data.columns:
            daily_sum = day_data.groupby('Nhân Viên')['Số Giờ'].sum().reindex(EMPLOYEES, fill_value=0.0).reset_index()
        else:
            daily_sum = pd.DataFrame({"Nhân Viên": EMPLOYEES, "Số Giờ": [0.0]*len(EMPLOYEES)})
        
        chart_d = alt.Chart(daily_sum).mark_bar().encode(
            x='Nhân Viên:N', y='Số Giờ:Q',
            color=alt.condition(alt.datum['Số Giờ'] > DAILY_LIMIT, alt.value('#DC2626'), alt.value('#10B981'))
        ).properties(height=250)
        st.altair_chart(chart_d + alt.Chart(pd.DataFrame({'y': [DAILY_LIMIT]})).mark_rule(color='red', strokeDash=[5,5]).encode(y='y:Q'), use_container_width=True)

        for _, row in daily_sum.iterrows():
            st.markdown(f"⚠️ **{row['Nhân Viên']}** quá tải: <span style='color:red;'><b>{row['Số Giờ']:.1f}h</b></span>" if row['Số Giờ'] > DAILY_LIMIT else f"✅ **{row['Nhân Viên']}**: {row['Số Giờ']:.1f}h")

    with col_cr:
        st.markdown("### 🗓️ Tổng Hợp Tuần Hiện Tại (T2 - T6)")
        today = datetime.now()
        start_w = today - timedelta(days=today.weekday())
        end_w = start_w + timedelta(days=4)
        st.caption(f"Chu kỳ: {start_w.strftime('%d/%m')} đến {end_w.strftime('%d/%m')}")
        
        # SỬA LỖI: Kiểm tra cấu trúc tuần an toàn
        if not df_master.empty:
            df_tmp = df_master.copy()
            df_tmp['Ngày'] = pd.to_datetime(df_tmp['Ngày'], errors='coerce')
            week_data = df_tmp[(df_tmp['Ngày'] >= pd.Timestamp(start_w.date())) & (df_tmp['Ngày'] <= pd.Timestamp(end_w.date()))]
            if not week_data.empty and 'Nhân Viên' in week_data.columns and 'Số Giờ' in week_data.columns:
                weekly_sum = week_data.groupby('Nhân Viên')['Số Giờ'].sum().reindex(EMPLOYEES, fill_value=0.0).reset_index()
            else:
                weekly_sum = pd.DataFrame({"Nhân Viên": EMPLOYEES, "Số Giờ": [0.0]*len(EMPLOYEES)})
        else:
            weekly_sum = pd.DataFrame({"Nhân Viên": EMPLOYEES, "Số Giờ": [0.0]*len(EMPLOYEES)})
            
        chart_w = alt.Chart(weekly_sum).mark_bar().encode(
            x='Nhân Viên:N', y='Số Giờ:Q',
            color=alt.condition(alt.datum['Số Giờ'] > WEEKLY_LIMIT, alt.value('#B91C1C'), alt.value('#2563EB'))
        ).properties(height=250)
        st.altair_chart(chart_w + alt.Chart(pd.DataFrame({'y': [WEEKLY_LIMIT]})).mark_rule(color='red', strokeDash=[5,5]).encode(y='y:Q'), use_container_width=True)

        for _, row in weekly_sum.iterrows():
            st.markdown(f"🚨 **{row['Nhân Viên']}** vượt quota tuần: <span style='color:red;'><b>{row['Số Giờ']:.1f}h</b></span>" if row['Số Giờ'] > WEEKLY_LIMIT else f"🔹 **{row['Nhân Viên']}**: {row['Số Giờ']:.1f}h")

    # --- XUẤT CHAT TEXT ---
    st.divider()
    st.subheader("📋 Trích Xuất Báo Cáo Nhanh Cho Group Chat")
    today_str = datetime.now().strftime("%Y-%m-%d")
    today_tasks = df_master[df_master['Ngày'] == today_str] if not df_master.empty else pd.DataFrame()
    chat_txt = f"📝 **BÁO CÁO TIẾN ĐỘ TEAM NGÀY {datetime.now().strftime('%d/%m/%Y')}**\n"
    if today_tasks.empty: chat_txt += "Chưa có ai đăng ký task."
    else:
        for emp in EMPLOYEES:
            emp_tasks = today_tasks[today_tasks['Nhân Viên'] == emp]
            if not emp_tasks.empty:
                chat_txt += f"\n👤 **{emp}** ({emp_tasks['Số Giờ'].sum():.1f}h/8.8h):\n"
                for _, r in emp_tasks.iterrows(): chat_txt += f"   - {r['Trạng Thái']} {r['Công Việc']} ({r['Số Giờ']}h)\n"
    st.code(chat_txt, language="markdown")

    # --- RESET ADMIN ---
    st.divider()
    with st.expander("🚨 Vùng Quản Trị Hệ Thống (Xóa dữ liệu)"):
        password = st.text_input("Mã bảo mật xác thực", type="password")
        if st.button("❌ TIẾN HÀNH XÓA SẠCH GOOGLE SHEETS"):
            if password == "00000":
                blank_df = pd.DataFrame(columns=["Ngày", "Nhân Viên", "Công Việc", "Số Giờ", "Trạng Thái", "Lý Do OT", "Timestamp"])
                conn.update(data=blank_df)
                st.success("Đã dọn sạch dữ liệu trên Google Sheets Cloud!")
                st.rerun()
            else: st.error("Mã bảo mật sai!")
