//
//  ContentView.swift
//  ShayHRApp
//
//  Created by Arjun Mittra on 3/17/25.
//

import SwiftUI

struct ContentView: View {
    @StateObject private var healthManager = HealthManager()
    
    var body: some View {
        VStack {
            Text("Current Heart Rate: \(Int(healthManager.heartRate)) BPM")
                .font(.title)
                .padding()
            
            if !healthManager.alertMessage.isEmpty {
                Text(healthManager.alertMessage)
                    .foregroundColor(.red)
                    .bold()
                    .padding()
            }
        }
        .onAppear {
            healthManager.requestAuthorization()
        }
    }
        
}

