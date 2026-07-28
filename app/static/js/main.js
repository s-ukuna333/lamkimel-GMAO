function getStorage(key) {
    try { return localStorage.getItem(key) } catch(e) { return null }
}
function setStorage(key, val) {
    try { localStorage.setItem(key, val) } catch(e) {}
}

/* CSRF token for AJAX POST */
var csrfToken = $('meta[name="csrf-token"]').attr('content');
$(document).ajaxSend(function(e, xhr, settings) {
    if (settings.type && settings.type.toUpperCase() === 'POST') {
        xhr.setRequestHeader('X-CSRFToken', csrfToken);
    }
});

$(document).ready(function() {
    try { initTheme(); } catch(e) {}
    try { initDataTables(); } catch(e) {}
    try { initNotifications(); } catch(e) {}
    try { initSidebar(); } catch(e) {}
    try { initThemeToggle(); } catch(e) {}
    try { initToastSystem(); } catch(e) {}
    try { setInterval(initNotifications, 120000); } catch(e) {}
    try { initLayout(); } catch(e) {}
});

function initLayout() {
    if ($(window).width() >= 992) {
        $('body').addClass('sidebar-collapsed');
    }
}

function initDataTables() {
    $('.datatable').each(function() {
        if (!$.fn.DataTable.isDataTable(this)) {
            $(this).DataTable({
                language: { url: '//cdn.datatables.net/plug-ins/1.13.6/i18n/fr-FR.json' },
                pageLength: 25,
                order: [],
                responsive: true
            });
        }
    });
}

function initNotifications() {
    $.get('/notifications/non-lues', function(data) {
        var badge = $('#notifCount');
        if (data.count > 0) {
            badge.text(data.count).show();
            if (badge.parent().find('.pulse-dot').length === 0) {
                badge.after('<span class="pulse-dot"></span>');
            }
        } else {
            badge.hide();
            badge.parent().find('.pulse-dot').remove();
        }
        var list = $('#notifList');
        list.empty();
        if (data.notifications.length > 0) {
            data.notifications.forEach(function(n) {
                var icon = n.type === 'danger' ? 'bi-exclamation-circle text-danger' :
                          n.type === 'warning' ? 'bi-exclamation-triangle text-warning' :
                          'bi-info-circle text-info';
                list.append(
                    '<li><a class="dropdown-item notification-item" href="#" onclick="marquerLu(' + n.id + ');return false;">' +
                    '<div class="d-flex"><i class="bi ' + icon + ' me-2"></i>' +
                    '<div><small class="text-muted">' + n.date + '</small><br>' + n.message + '</div></div></a></li>'
                );
            });
            list.append('<li><hr class="dropdown-divider"></li>');
            list.append('<li><a class="dropdown-item text-center small" href="/notifications/marquer-tout-lu" onclick="marquerToutLu();return false;">Tout marquer comme lu</a></li>');
            list.append('<li><a class="dropdown-item text-center small" href="/notifications/">Voir toutes les notifications</a></li>');
        } else {
            list.append('<li><span class="dropdown-item-text text-muted text-center py-3"><i class="bi bi-check-all fs-3 d-block"></i>Aucune notification</span></li>');
        }
    }).fail(function() {
        $('#notifList').html('<li><span class="dropdown-item-text text-muted">Erreur de chargement</span></li>');
    });
}

function marquerLu(id) {
    $.post('/notifications/marquer-lu/' + id, function() {
        initNotifications();
    }).fail(function() {
        showToast('danger', 'Erreur lors du marquage de la notification');
    });
}

function marquerToutLu() {
    $.post('/notifications/marquer-tout-lu', function() {
        initNotifications();
        showToast('success', 'Toutes les notifications marquees comme lues');
    }).fail(function() {
        showToast('danger', 'Erreur lors du marquage des notifications');
    });
}

function initSidebar() {
    $('#sidebarToggle').click(function() {
        if ($(window).width() < 992) {
            $('#sidebar').toggleClass('open');
            $('#sidebarOverlay').toggleClass('open');
        } else {
            $('body').toggleClass('sidebar-collapsed');
            setStorage('sidebar-collapsed', $('body').hasClass('sidebar-collapsed') ? '1' : '');
        }
    });
    $('#sidebarOverlay').click(function() {
        $('#sidebar').removeClass('open');
        $('#sidebarOverlay').removeClass('open');
    });
    $('#sidebarSearch').on('input', function() {
        var query = $(this).val().toLowerCase();
        $('.sidebar-link').each(function() {
            var match = $(this).text().toLowerCase().includes(query);
            if (match) {
                $(this).css('display', 'flex').show();
            } else {
                $(this).hide();
            }
        });
    });
    $(document).on('click', '.sidebar-link', function() {
        if ($(window).width() < 992) {
            $('#sidebar').removeClass('open');
            $('#sidebarOverlay').removeClass('open');
        }
    });
}

function initLayout() {
    if ($(window).width() >= 992) {
        var stored = getStorage('sidebar-collapsed');
        if (stored === null) {
            $('body').addClass('sidebar-collapsed');
            setStorage('sidebar-collapsed', '1');
        } else if (stored === '1') {
            $('body').addClass('sidebar-collapsed');
        }
    }
}

function initTheme() {
    var stored = getStorage('gmao-theme');
    if (stored) {
        applyTheme(stored, false);
    } else {
        var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        applyTheme(prefersDark ? 'dark' : 'light', false);
    }
    if (window.matchMedia) {
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function(e) {
            if (!getStorage('gmao-theme')) {
                applyTheme(e.matches ? 'dark' : 'light', false);
            }
        });
    }
}

function applyTheme(theme, userInitiated) {
    if (userInitiated === undefined) userInitiated = true;
    document.documentElement.setAttribute('data-bs-theme', theme);
    setStorage('gmao-theme', theme);
    var icon = $('#themeToggle i');
    if (icon.length) {
        if (theme === 'dark') {
            icon.removeClass('bi-sun-fill').addClass('bi-moon-fill');
        } else {
            icon.removeClass('bi-moon-fill').addClass('bi-sun-fill');
        }
    }
    document.cookie = 'theme=' + theme + ';path=/;max-age=' + (365 * 24 * 60 * 60);
    updateChartTheme(theme);
}

function initThemeToggle() {
    $(document).on('click', '#themeToggle', function() {
        var current = document.documentElement.getAttribute('data-bs-theme') || 'light';
        applyTheme(current === 'dark' ? 'light' : 'dark');
    });
}

/* Chart.js Dark Mode */
function updateChartTheme(theme) {
    if (!window.Chart) return;
    try {
        var isDark = theme === 'dark';
        var color = isDark ? '#94a3b8' : '#6c757d';
        var grid = isDark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)';
        Chart.defaults.color = color;
        Chart.defaults.borderColor = grid;
        var charts = [];
        if (typeof Chart.getChart === 'function') {
            var ids = Chart.registry ? Object.keys(Chart.registry.instances || {}) : [];
            ids.forEach(function(id) {
                var c = Chart.getChart(id);
                if (c) charts.push(c);
            });
        }
        Object.values(Chart.instances || {}).forEach(function(c) { if (!charts.includes(c)) charts.push(c); });
        charts.forEach(function(chart) {
            if (!chart || !chart.options) return;
            chart.options.plugins = chart.options.plugins || {};
            chart.options.plugins.legend = chart.options.plugins.legend || {};
            chart.options.plugins.legend.labels = chart.options.plugins.legend.labels || {};
            chart.options.plugins.legend.labels.color = color;
            if (chart.options.scales) {
                Object.values(chart.options.scales).forEach(function(scale) {
                    if (!scale) return;
                    scale.grid = scale.grid || {};
                    scale.grid.color = grid;
                    scale.ticks = scale.ticks || {};
                    scale.ticks.color = color;
                });
            }
            chart.update();
        });
    } catch(e) {}
}

function initToastSystem() {
    window.showToast = function(type, message, title) {
        var icons = {
            success: 'bi-check-circle-fill text-success',
            danger: 'bi-exclamation-circle-fill text-danger',
            warning: 'bi-exclamation-triangle-fill text-warning',
            info: 'bi-info-circle-fill text-info'
        };
        var titles = {
            success: 'Succes',
            danger: 'Erreur',
            warning: 'Attention',
            info: 'Information'
        };
        var toast = $(
            '<div class="toast toast-gmao" role="alert" aria-live="assertive" aria-atomic="true" data-bs-delay="4000">' +
            '<div class="toast-header">' +
            '<i class="bi ' + (icons[type] || icons.info) + ' me-2"></i>' +
            '<strong class="me-auto">' + (title || titles[type] || 'Notification') + '</strong>' +
            '<button type="button" class="btn-close" data-bs-dismiss="toast"></button>' +
            '</div>' +
            '<div class="toast-body">' + message + '</div>' +
            '</div>'
        );
        $('#toast-container').append(toast);
        var bsToast = new bootstrap.Toast(toast[0]);
        bsToast.show();
        toast.on('hidden.bs.toast', function() { $(this).remove(); });
    };
}

function showLoading(selector) {
    $(selector).html(
        '<div class="text-center py-5">' +
        '<div class="spinner-gmao"></div>' +
        '<p class="text-muted mt-2">Chargement...</p>' +
        '</div>'
    );
}

function formatDate(dateStr) {
    if (!dateStr) return '-';
    var d = new Date(dateStr);
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    var d = new Date(dateStr);
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}
