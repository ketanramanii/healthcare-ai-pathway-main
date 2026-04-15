/**
 * Bluetooth Smartwatch Service
 * Modular JavaScript class for integrating Bluetooth smartwatch functionality
 * Can be easily imported into any of your existing HTML pages
 */

class BluetoothHealthService {
    constructor() {
        // Device connection
        this.device = null;
        this.server = null;
        this.connected = false;

        // Characteristics
        this.heartRateCharacteristic = null;
        this.batteryCharacteristic = null;
        this.heartRatePollTimer = null;

        // Services UUIDs
        this.SERVICES = {
            HEART_RATE: 0x180D,
            BATTERY: 0x180F,
            DEVICE_INFO: 0x180A,
            FITNESS_MACHINE: 0x1826,
            BLOOD_PRESSURE: 0x1810,
            HEALTH_THERMOMETER: 0x1809,
            WEIGHT_SCALE: 0x181D,
            GLUCOSE: 0x1808
        };

        // Characteristics UUIDs
        this.CHARACTERISTICS = {
            HEART_RATE: 0x2A37,
            BATTERY_LEVEL: 0x2A19,
            MANUFACTURER_NAME: 0x2A29,
            MODEL_NUMBER: 0x2A24,
            SERIAL_NUMBER: 0x2A25,
            FIRMWARE_REVISION: 0x2A26
        };

        // Data storage
        this.healthData = {
            heartRate: null,
            steps: 0,
            calories: 0,
            distance: 0,
            bloodOxygen: null,
            sleepHours: null,
            batteryLevel: null,
            lastUpdate: null
        };

        // Callbacks
        this.onDataUpdate = null;
        this.onConnectionChange = null;
        this.onError = null;
    }

    /**
     * Check if browser supports Web Bluetooth
     */
    isSupported() {
        return 'bluetooth' in navigator;
    }

    /**
     * Connect to a Bluetooth device
     */
    async connect() {
        if (!this.isSupported()) {
            throw new Error('Web Bluetooth API is not supported in this browser');
        }

        try {
            // Request device
            this.device = await navigator.bluetooth.requestDevice({
                acceptAllDevices: true,
                optionalServices: [
                    this.SERVICES.HEART_RATE,
                    this.SERVICES.FITNESS_MACHINE,
                    this.SERVICES.BATTERY,
                    this.SERVICES.DEVICE_INFO,
                    this.SERVICES.BLOOD_PRESSURE,
                    this.SERVICES.HEALTH_THERMOMETER,
                    this.SERVICES.WEIGHT_SCALE
                ]
            });

            // Connect to GATT server
            this.server = await this.device.gatt.connect();
            this.connected = true;

            // Set up disconnect handler
            this.device.addEventListener('gattserverdisconnected', () => {
                this.handleDisconnect();
            });

            // Initialize services
            await this.initializeServices();

            // Push an initial data snapshot right after connection.
            this.emitDataUpdate();

            if (this.onConnectionChange) {
                this.onConnectionChange(true, this.device.name);
            }

            return {
                success: true,
                deviceName: this.device.name,
                deviceId: this.device.id
            };

        } catch (error) {
            this.connected = false;
            if (this.onError) {
                this.onError('Connection failed: ' + error.message);
            }
            throw error;
        }
    }

    /**
     * Initialize all available services
     */
    async initializeServices() {
        // Get device information
        await this.getDeviceInfo();

        // Set up heart rate monitoring
        await this.setupHeartRateMonitoring();

        // Get battery level
        await this.getBatteryLevel();

        // Attempt an immediate read for devices that do not push notifications right away.
        await this.readHeartRateSafe();

        // Keep a lightweight poll running as fallback for devices with sparse notifications.
        this.startHeartRatePolling();
    }

    /**
     * Get device information
     */
    async getDeviceInfo() {
        try {
            const service = await this.server.getPrimaryService(this.SERVICES.DEVICE_INFO);
            const deviceInfo = {};

            // Try to read various info characteristics
            try {
                const char = await service.getCharacteristic(this.CHARACTERISTICS.MANUFACTURER_NAME);
                const value = await char.readValue();
                deviceInfo.manufacturer = new TextDecoder().decode(value);
            } catch (e) {}

            try {
                const char = await service.getCharacteristic(this.CHARACTERISTICS.MODEL_NUMBER);
                const value = await char.readValue();
                deviceInfo.model = new TextDecoder().decode(value);
            } catch (e) {}

            try {
                const char = await service.getCharacteristic(this.CHARACTERISTICS.SERIAL_NUMBER);
                const value = await char.readValue();
                deviceInfo.serial = new TextDecoder().decode(value);
            } catch (e) {}

            try {
                const char = await service.getCharacteristic(this.CHARACTERISTICS.FIRMWARE_REVISION);
                const value = await char.readValue();
                deviceInfo.firmware = new TextDecoder().decode(value);
            } catch (e) {}

            return deviceInfo;

        } catch (error) {
            console.log('Device info service not available');
            return null;
        }
    }

    /**
     * Setup heart rate monitoring with notifications
     */
    async setupHeartRateMonitoring() {
        try {
            const service = await this.server.getPrimaryService(this.SERVICES.HEART_RATE);
            this.heartRateCharacteristic = await service.getCharacteristic(this.CHARACTERISTICS.HEART_RATE);

            // Start notifications
            await this.heartRateCharacteristic.startNotifications();

            // Listen for changes
            this.heartRateCharacteristic.addEventListener('characteristicvaluechanged', (event) => {
                this.handleHeartRateChanged(event);
            });

            return true;

        } catch (error) {
            console.log('Heart rate service not available');
            return false;
        }
    }

    /**
     * Handle heart rate data updates
     */
    handleHeartRateChanged(event) {
        const value = event.target.value;
        const flags = value.getUint8(0);
        const isHeartRate16Bit = (flags & 0x01) === 0x01;
        const heartRate = isHeartRate16Bit ? value.getUint16(1, true) : value.getUint8(1);

        this.healthData.heartRate = heartRate;
        this.healthData.lastUpdate = new Date();

        // Simulate related metrics (in production, these might come from device)
        this.updateRelatedMetrics(heartRate);

        // Trigger callback
        this.emitDataUpdate();
    }

    emitDataUpdate() {
        if (this.onDataUpdate) {
            this.onDataUpdate(this.healthData);
        }
    }

    /**
     * Update related health metrics based on heart rate
     * In production, these would come from the actual device
     */
    updateRelatedMetrics(heartRate) {
        // Estimate calories burned based on heart rate
        const calorieRate = (heartRate / 100) * 0.5; // Rough estimation
        this.healthData.calories += calorieRate;

        // Estimate steps (if activity detected)
        if (heartRate > 100) {
            this.healthData.steps += Math.floor(Math.random() * 5) + 1;
        }

        // Calculate distance (approximate)
        this.healthData.distance = this.healthData.steps * 0.0008; // km

        // Simulate blood oxygen (normally 95-100%)
        this.healthData.bloodOxygen = 95 + Math.floor(Math.random() * 5);
    }

    /**
     * Get battery level
     */
    async getBatteryLevel() {
        try {
            const service = await this.server.getPrimaryService(this.SERVICES.BATTERY);
            this.batteryCharacteristic = await service.getCharacteristic(this.CHARACTERISTICS.BATTERY_LEVEL);

            const value = await this.batteryCharacteristic.readValue();
            const batteryLevel = value.getUint8(0);

            this.healthData.batteryLevel = batteryLevel;

            return batteryLevel;

        } catch (error) {
            console.log('Battery service not available');
            return null;
        }
    }

    /**
     * Manually read current heart rate value
     */
    async readHeartRate() {
        if (!this.heartRateCharacteristic) {
            throw new Error('Heart rate monitoring not initialized');
        }

        try {
            const value = await this.heartRateCharacteristic.readValue();
            const flags = value.getUint8(0);
            const isHeartRate16Bit = (flags & 0x01) === 0x01;
            const heartRate = isHeartRate16Bit ? value.getUint16(1, true) : value.getUint8(1);

            this.healthData.heartRate = heartRate;
            this.healthData.lastUpdate = new Date();
            this.updateRelatedMetrics(heartRate);
            this.emitDataUpdate();

            return heartRate;
        } catch (error) {
            if (this.onError) {
                this.onError('Failed to read heart rate: ' + error.message);
            }
            throw error;
        }
    }

    async readHeartRateSafe() {
        try {
            await this.readHeartRate();
            return true;
        } catch (error) {
            return false;
        }
    }

    startHeartRatePolling(intervalMs = 5000) {
        this.stopHeartRatePolling();
        this.heartRatePollTimer = setInterval(async () => {
            if (!this.isConnected()) {
                this.stopHeartRatePolling();
                return;
            }
            await this.readHeartRateSafe();
            await this.getBatteryLevel();
            this.emitDataUpdate();
        }, intervalMs);
    }

    stopHeartRatePolling() {
        if (this.heartRatePollTimer) {
            clearInterval(this.heartRatePollTimer);
            this.heartRatePollTimer = null;
        }
    }

    /**
     * Get current health data
     */
    getHealthData() {
        return { ...this.healthData };
    }

    /**
     * Disconnect from device
     */
    async disconnect() {
        if (this.device && this.device.gatt.connected) {
            await this.device.gatt.disconnect();
        }
        this.handleDisconnect();
    }

    /**
     * Handle device disconnection
     */
    handleDisconnect() {
        this.connected = false;
        this.device = null;
        this.server = null;
        this.heartRateCharacteristic = null;
        this.batteryCharacteristic = null;
        this.stopHeartRatePolling();

        if (this.onConnectionChange) {
            this.onConnectionChange(false);
        }
    }

    /**
     * Check if device is connected
     */
    isConnected() {
        return this.connected && this.device && this.device.gatt.connected;
    }

    /**
     * Export health data as JSON
     */
    exportData() {
        return {
            timestamp: new Date().toISOString(),
            deviceName: this.device ? this.device.name : 'Unknown',
            data: this.healthData
        };
    }

    /**
     * Save data to localStorage
     */
    saveToLocalStorage(key = 'healthData') {
        const data = this.exportData();
        localStorage.setItem(key, JSON.stringify(data));
    }

    /**
     * Load data from localStorage
     */
    loadFromLocalStorage(key = 'healthData') {
        const stored = localStorage.getItem(key);
        if (stored) {
            const data = JSON.parse(stored);
            this.healthData = data.data;
            return data;
        }
        return null;
    }
}

// Export for use in other files
if (typeof module !== 'undefined' && module.exports) {
    module.exports = BluetoothHealthService;
}
