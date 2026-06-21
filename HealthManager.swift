import SwiftUI
import HealthKit

class HealthManager: ObservableObject {
    private let healthStore = HKHealthStore()
    @Published var heartRate: Double = 0
    @Published var alertMessage: String = ""
    
    let heartRateHighThreshold: Double = 150
    let heartRateLowThreshold: Double = 70
    
    init() {
        requestAuthorization()
        startHeartRateQuery()
    }
    
    func requestAuthorization() {
        let heartRateType = HKQuantityType.quantityType(forIdentifier: .heartRate)!
        let typesToRead: Set = [heartRateType]

        healthStore.requestAuthorization(toShare: nil, read: typesToRead) { success, error in
            if !success {
                print("HealthKit authorization failed: \(String(describing: error))")
            }
        }
    }
    
    private func startHeartRateQuery() {
        print("Came to startHeartRateQuery")
        let heartRateType = HKQuantityType.quantityType(forIdentifier: .heartRate)!
        let query = HKAnchoredObjectQuery(
            type: heartRateType,
            predicate: nil,
            anchor: nil,
            limit: HKObjectQueryNoLimit
        ) { _, samples, _, _, _ in
            guard let samples = samples as? [HKQuantitySample] else { return }
            DispatchQueue.main.async {
                self.processHeartRateSamples(samples)
            }
        }
        
        query.updateHandler = { _, samples, _, _, _ in
            guard let samples = samples as? [HKQuantitySample] else { return }
            DispatchQueue.main.async {
                self.processHeartRateSamples(samples)
            }
        }
        
        healthStore.execute(query)
    }
    
    private func processHeartRateSamples(_ samples: [HKQuantitySample]) {
        let recentSamples = samples.filter { sample in
            let twoMinutesAgo = Date().addingTimeInterval(-120)
            return sample.startDate >= twoMinutesAgo
        }
        
        if let latestSample = recentSamples.last {
            let bpm = latestSample.quantity.doubleValue(for: HKUnit(from: "count/min"))
            heartRate = bpm
            
            if bpm > heartRateHighThreshold {
                alertMessage = "Heart rate exceeded \(heartRateHighThreshold) BPM in the last 2 minutes!"
                sendHeartRateAlert(heartRate: bpm, status: "high", timestamp: latestSample.startDate) // Send API request
            } else if bpm < heartRateLowThreshold {
                alertMessage = "Heart rate below \(heartRateLowThreshold) BPM in the last 2 minutes!"
                sendHeartRateAlert(heartRate: bpm, status: "low", timestamp: latestSample.startDate) // Send API request
            } else {
                alertMessage = ""
            }
        }
    }

    
    private func sendHeartRateAlert(heartRate: Double, status: String, timestamp: Date) {
        let url = URL(string: "http://ec2-18-217-145-88.us-east-2.compute.amazonaws.com/heart-rate")!
        
        let dateFormatter = ISO8601DateFormatter()
        let timestampString = dateFormatter.string(from: timestamp)
        
        let payload: [String: Any] = [
            "heartRate": heartRate,
            "status": status,
            "timestamp": timestampString
        ]
        
        guard let jsonData = try? JSONSerialization.data(withJSONObject: payload) else {
            print("Failed to encode JSON payload")
            return
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = jsonData
        
        let task = URLSession.shared.dataTask(with: request) { data, response, error in
            if let error = error {
                print("API request failed: \(error.localizedDescription)")
            } else if let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 {
                print("Heart rate alert successfully sent!")
            } else {
                print("Unexpected response from server")
            }
        }
        task.resume()
    }

}
