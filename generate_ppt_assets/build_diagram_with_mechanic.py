import matplotlib.pyplot as plt
import matplotlib.patches as patches

def generate_class_diagram_with_mechanic():
    fig, ax = plt.subplots(figsize=(14, 8.2), dpi=300)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    def draw_class(x, y, w, h, name, attrs, border_color='#1E3A8A', header_bg='#1E3A8A'):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle='square,pad=0', ec=border_color, fc='#FFFFFF', lw=1.5)
        ax.add_patch(rect)
        th = 3.6
        t_rect = patches.Rectangle((x, y + h - th), w, th, ec=border_color, fc=header_bg, lw=1.5)
        ax.add_patch(t_rect)
        ax.text(x + w/2, y + h - th/2, name, color='#FFFFFF', fontsize=9, fontweight='bold', ha='center', va='center')
        
        curr_y = y + h - th - 1.5
        for a in attrs:
            ax.text(x + 0.8, curr_y, a, color='#1E293B', fontsize=6.6, va='center')
            curr_y -= 1.45

    # Top Row
    # 1. Vehicle (Far Left)
    draw_class(3, 71, 18, 25, 'Vehicle', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ vehicle_number : String',
        '+ vehicle_type : String',
        '+ brand : String',
        '+ model : String',
        '+ fuel_type : String'
    ], border_color='#0284C7', header_bg='#0284C7')

    # 2. User (Left-Center)
    draw_class(24, 71, 19, 25, 'User', [
        '+ PK id : Integer',
        '+ full_name : String',
        '+ email : String',
        '+ phone : String',
        '+ password : String',
        '+ role : String'
    ], border_color='#1E3A8A', header_bg='#1E3A8A')

    # 3. ServiceProvider (Right-Center)
    draw_class(47, 71, 21, 25, 'ServiceProvider', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ provider_name : String',
        '+ email : String',
        '+ phone : String',
        '+ address : String',
        '+ status : String'
    ], border_color='#D97706', header_bg='#D97706')

    # 4. Mechanic (Top-Right) -> ADDED EXPLICITLY!
    draw_class(71, 71, 25, 25, 'Mechanic', [
        '+ PK id : Integer',
        '+ FK provider_id : Integer',
        '+ name : String',
        '+ phone : String',
        '+ specialization : String',
        '+ experience : Integer',
        '+ availability_status : String'
    ], border_color='#059669', header_bg='#059669')

    # Middle Row
    # 5. Reminder (Middle Left)
    draw_class(3, 38, 18, 22, 'Reminder', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ reminder_type : String',
        '+ reminder_date : Date',
        '+ status : String'
    ], border_color='#0284C7', header_bg='#0284C7')

    # 6. Booking (Center)
    draw_class(33, 36, 26, 26, 'Booking', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ FK provider_id : Integer',
        '+ FK service_id : Integer',
        '+ FK mechanic_id : Integer',
        '+ booking_date : DateTime',
        '+ status : String',
        '+ total_amount : Decimal'
    ], border_color='#1E3A8A', header_bg='#1E3A8A')

    # 7. Service (Middle Right)
    draw_class(64, 38, 18, 24, 'Service', [
        '+ PK id : Integer',
        '+ FK provider_id : Integer',
        '+ service_name : String',
        '+ category : String',
        '+ price : Decimal',
        '+ availability : Boolean'
    ], border_color='#D97706', header_bg='#D97706')

    # 8. Payment (Far Right)
    draw_class(84, 38, 15, 24, 'Payment', [
        '+ PK id : Integer',
        '+ FK booking_id : Integer',
        '+ method : String',
        '+ amount : Decimal',
        '+ status : String'
    ], border_color='#DC2626', header_bg='#DC2626')

    # Bottom Row
    # 9. ServiceRecord (Bottom Left)
    draw_class(5, 5, 23, 25, 'ServiceRecord', [
        '+ PK id : Integer',
        '+ FK booking_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ service_details : Text',
        '+ parts_used : Text',
        '+ service_cost : Decimal',
        '+ completed_date : DateTime'
    ], border_color='#059669', header_bg='#059669')

    # 10. Review (Bottom Center)
    draw_class(37, 5, 23, 24, 'Review', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK provider_id : Integer',
        '+ FK booking_id : Integer',
        '+ rating : Integer',
        '+ comment : Text'
    ], border_color='#D97706', header_bg='#D97706')

    # 11. Complaint (Bottom Right)
    draw_class(69, 5, 23, 24, 'Complaint', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK booking_id : Integer',
        '+ subject : String',
        '+ description : Text',
        '+ status : String'
    ], border_color='#DC2626', header_bg='#DC2626')

    # Connections
    def draw_assoc(x1, y1, x2, y2, label='1..*'):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color='#475569', lw=1.3))
        mx, my = (x1 + x2)/2, (y1 + y2)/2
        ax.text(mx, my + 0.8, label, color='#1E3A8A', fontsize=7, fontweight='bold', ha='center')

    # User -> Vehicle
    draw_assoc(24, 83, 21, 83)
    # User -> ServiceProvider
    draw_assoc(43, 83, 47, 83)
    # ServiceProvider -> Mechanic (Employs)
    draw_assoc(68, 83, 71, 83)
    # ServiceProvider -> Service
    draw_assoc(57, 71, 73, 62)
    # User -> Booking
    draw_assoc(33, 71, 44, 62)
    # Vehicle -> Booking
    draw_assoc(12, 71, 33, 50)
    # ServiceProvider -> Booking
    draw_assoc(57, 71, 48, 62)
    # Mechanic -> Booking (Assigned to)
    draw_assoc(83, 71, 59, 52)
    # Service -> Booking
    draw_assoc(64, 50, 59, 50)
    # Booking -> Payment
    draw_assoc(59, 48, 84, 48)
    # Booking -> ServiceRecord
    draw_assoc(33, 48, 17, 30)
    # Booking -> Review
    draw_assoc(48, 36, 48, 29)
    # Booking -> Complaint
    draw_assoc(55, 36, 75, 29)
    # Vehicle -> Reminder
    draw_assoc(12, 71, 12, 60)

    plt.tight_layout()
    plt.savefig('generate_ppt_assets/class_diagram_with_mechanic.png', dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print('Class diagram with Mechanic generated.')

if __name__ == '__main__':
    generate_class_diagram_with_mechanic()
