$(function () {
    // ApexCharts instance variable
    let salesOverviewChart;

    // Function to fetch data for the chart and render it
    async function fetchAndRenderSalesOverviewChart() {
        try {
            const response = await fetch('/api/daily-attendance-summary/'); // Your API endpoint
            const data = await response.json();
            console.log(response)
            if (response.ok) {
                // Update options_sales_overview with dynamic data
                options_sales_overview.series[0].data = data.series[0].data; // Assuming 'Checked In' is the first series
                options_sales_overview.series[1].data = data.series[1].data; // Assuming 'Checked Out' is the second series
                options_sales_overview.xaxis.categories = data.categories;

                // If chart already exists, update it, otherwise create it
                if (salesOverviewChart) {
                    salesOverviewChart.updateOptions(options_sales_overview);
                } else {
                    salesOverviewChart = new ApexCharts(document.querySelector("#sales-overview"), options_sales_overview);
                    salesOverviewChart.render();
                }
            } else {
                console.error('Failed to fetch daily attendance summary:', data);
                // Optionally display an error message on the UI
            }
        } catch (error) {
            console.error('Network or unexpected error fetching chart data:', error);
            // Optionally display an error message on the UI
        }
    }

    // -----------------------------------------------------------------------
    // sales overview chart options
    // -----------------------------------------------------------------------

    var options_sales_overview = {
        series: [
            {
                name: "Checked In", // Changed name to reflect attendance data
                data: [], // Will be populated dynamically
            },
            {
                name: "Checked Out", // Changed name to reflect attendance data
                data: [], // Will be populated dynamically
            },
        ],
        chart: {
            type: "bar",
            height: 275,
            toolbar: {
                show: false,
            },
            foreColor: "#adb0bb",
            fontFamily: "inherit",
            sparkline: {
                enabled: false,
            },
        },
        grid: {
            show: false,
            borderColor: "transparent",
            padding: {
                left: 0,
                right: 0,
                bottom: 0,
            },
        },
        plotOptions: {
            bar: {
                horizontal: false,
                columnWidth: "25%",
                endingShape: "rounded",
                borderRadius: 5,
            },
        },
        colors: ["var(--bs-primary)", "var(--bs-secondary)"], // Keep original colors or adjust as needed
        dataLabels: {
            enabled: false,
        },
        yaxis: {
            show: true,
            min: 0, // Set min to 0 for counts
            max: undefined, // Let ApexCharts determine max based on data
            tickAmount: 3,
        },
        stroke: {
            show: true,
            width: 5,
            lineCap: "butt",
            colors: ["transparent"],
        },
        xaxis: {
            type: "category",
            categories: [], // Will be populated dynamically
            axisBorder: {
                show: false,
            },
        },
        fill: {
            opacity: 1,
        },
        tooltip: {
            theme: "dark",
        },
        legend: {
            show: true, // Set to true to show "Checked In" and "Checked Out" labels
            position: 'top',
            horizontalAlign: 'right',
            markers: {
                radius: 12,
            },
        },
    };

    // Initial fetch and render of the chart when the document is ready
    fetchAndRenderSalesOverviewChart();

    // You might also want to set an interval to refresh this chart periodically,
    // similar to how you poll for new RFID scans.
    // For example, to refresh every 5 minutes (300000 ms):
    // setInterval(fetchAndRenderSalesOverviewChart, 300000);

});
