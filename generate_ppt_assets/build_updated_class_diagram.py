import matplotlib.pyplot as plt
import matplotlib.patches as patches

def generate_updated_class_diagram():
    fig, ax = plt.subplots(figsize=(13, 7.8), dpi=300)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    def draw_class(x, y, w, h, name, attrs, border_color='#1E3A8A', header_bg='#1E3A8A'):
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle='square,pad=0', ec=border_color, fc='#FFFFFF', lw=1.6)
        ax.add_patch(rect)
        th = 3.6
        t_rect = patches.Rectangle((x, y + h - th), w, th, ec=border_color, fc=header_bg, lw=1.6)
        ax.add_patch(t_rect)
        ax.text(x + w/2, y + h - th/2, name, color='#FFFFFF', fontsize=9, fontweight='bold', ha='center', va='center')
        
        curr_y = y + h - th - 1.6
        for a in attrs:
            ax.text(x + 0.8, curr_y, a, color='#1E293B', fontsize=6.8, va='center')
            curr_y -= 1.5

    # Top Row
    # User (Center-Left)
    draw_class(28, 70, 20, 26, 'User', [
        '+ PK id : Integer',
        '+ full_name : String',
        '+ email : String',
        '+ phone : String',
        '+ password : String',
        '+ role : String'
    ], border_color='#1E3A8A', header_bg='#1E3A8A')

    # Vehicle (Far Left)
    draw_class(4, 70, 20, 26, 'Vehicle', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ vehicle_number : String',
        '+ vehicle_type : String',
        '+ brand : String',
        '+ model : String',
        '+ fuel_type : String'
    ], border_color='#0284C7', header_bg='#0284C7')

    # ServiceProvider (Center-Right)
    draw_class(52, 70, 22, 26, 'ServiceProvider', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ provider_name : String',
        '+ email : String',
        '+ phone : String',
        '+ address : String',
        '+ status : String'
    ], border_color='#D97706', header_bg='#D97706')

    # Service (Far Right)
    draw_class(77, 70, 19, 26, 'Service', [
        '+ PK id : Integer',
        '+ FK provider_id : Integer',
        '+ service_name : String',
        '+ category : String',
        '+ price : Decimal',
        '+ availability : Boolean'
    ], border_color='#059669', header_bg='#059669')

    # Middle Row: Booking (Center)
    draw_class(38, 36, 24, 26, 'Booking', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ FK provider_id : Integer',
        '+ FK service_id : Integer',
        '+ booking_date : DateTime',
        '+ status : String',
        '+ total_amount : Decimal'
    ], border_color='#1E3A8A', header_bg='#1E3A8A')

    # Middle Left: Reminder
    draw_class(8, 38, 20, 22, 'Reminder', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ reminder_type : String',
        '+ reminder_date : Date',
        '+ status : String'
    ], border_color='#0284C7', header_bg='#0284C7')

    # Middle Right: Payment
    draw_class(72, 38, 20, 23, 'Payment', [
        '+ PK id : Integer',
        '+ FK booking_id : Integer',
        '+ method : String',
        '+ transaction_id : String',
        '+ amount : Decimal',
        '+ status : String'
    ], border_color='#D97706', header_bg='#D97706')

    # Bottom Row
    # ServiceRecord (Bottom Left)
    draw_class(8, 6, 24, 25, 'ServiceRecord', [
        '+ PK id : Integer',
        '+ FK booking_id : Integer',
        '+ FK vehicle_id : Integer',
        '+ service_details : Text',
        '+ parts_used : Text',
        '+ service_cost : Decimal',
        '+ completed_date : DateTime'
    ], border_color='#059669', header_bg='#059669')

    # Review (Bottom Center)
    draw_class(38, 6, 24, 24, 'Review', [
        '+ PK id : Integer',
        '+ FK user_id : Integer',
        '+ FK provider_id : Integer',
        '+ FK booking_id : Integer',
        '+ rating : Integer',
        '+ comment : Text'
    ], border_color='#D97706', header_bg='#D97706')

    # Complaint (Bottom Right)
    draw_class(69, 6, 23, 24, 'Complaint', [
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

    draw_assoc(28, 83, 24, 83)
    draw_assoc(48, 83, 52, 83)
    draw_assoc(74, 83, 77, 83)
    draw_assoc(38, 70, 44, 62)
    draw_assoc(14, 70, 14, 60)
    draw_assoc(62, 70, 56, 62)
    draw_assoc(77, 70, 58, 60)
    draw_assoc(50, 36, 50, 30)
    draw_assoc(62, 48, 72, 48)
    draw_assoc(38, 48, 20, 31)
    draw_assoc(50, 36, 69, 20)

    plt.tight_layout()
    plt.savefig('generate_ppt_assets/class_diagram_updated.png', dpi=300, facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print('Updated class diagram generated.')

if __name__ == '__main__':
    generate_updated_class_diagram()
